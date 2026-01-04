import boto3
import json
import logging
from datetime import datetime, timedelta

# Initialize logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
cloudwatch = boto3.client('cloudwatch')
sns = boto3.client('sns')

# Replace with your SNS Topic ARN
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:975050024946:ELBErrorAlerts:fd852480-f680-4b2c-9609-2701adf409d5"

# Replace with your ELB name
LOAD_BALANCER_NAME = "kumar-loadbalancer"

# Threshold for 5xx errors
ERROR_THRESHOLD = 10

def lambda_handler(event, context):
    logger.info("Checking ELB 5xx errors...")

    # Define time range (last 5 minutes)
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=5)

    # Fetch metrics from CloudWatch
    response = cloudwatch.get_metric_statistics(
        Namespace='AWS/ApplicationELB',
        MetricName='HTTPCode_ELB_5XX_Count',
        Dimensions=[
            {'Name': 'LoadBalancer', 'Value': LOAD_BALANCER_NAME}
        ],
        StartTime=start_time,
        EndTime=end_time,
        Period=300,  # 5 minutes
        Statistics=['Sum']
    )

    datapoints = response.get('Datapoints', [])
    logger.info("CloudWatch response: %s", json.dumps(datapoints))

    if datapoints:
        error_count = int(datapoints[0]['Sum'])
        logger.info("5xx error count in last 5 minutes: %d", error_count)

        if error_count > ERROR_THRESHOLD:
            message = f"ALERT: ELB {LOAD_BALANCER_NAME} had {error_count} 5xx errors in the last 5 minutes."
            logger.warning(message)

            # Send SNS notification
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Message=message,
                Subject="ELB 5xx Error Spike Alert"
            )
    else:
        logger.info("No datapoints found for ELB 5xx errors.")

    return {
        'statusCode': 200,
        'body': json.dumps('Lambda execution completed')
    }
