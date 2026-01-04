import boto3
import json
import logging
from datetime import datetime, timedelta

# Initialize logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
cloudwatch = boto3.client('cloudwatch')
ec2 = boto3.client('ec2')
sns = boto3.client('sns')

# Replace with your SNS Topic ARN
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:975050024946:ELBErrorAlerts:fd852480-f680-4b2c-9609-2701adf409d5"

# Replace with your ELB name
LOAD_BALANCER_NAME = "kumar-loadbalancer"

# Thresholds
HIGH_THRESHOLD = 80   # percent
LOW_THRESHOLD = 20    # percent

# AMI and instance details for scaling up
AMI_ID = "ami-0abcdef1234567890"
INSTANCE_TYPE = "t2.micro"
KEY_NAME = "my-keypair"
SECURITY_GROUP_IDS = ["sg-0123456789abcdef0"]
SUBNET_ID = "subnet-0123456789abcdef0"

def lambda_handler(event, context):
    logger.info("Checking ELB network load...")

    # Define time range (last 5 minutes)
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=5)

    # Fetch metrics from CloudWatch
    response = cloudwatch.get_metric_statistics(
        Namespace='AWS/ApplicationELB',
        MetricName='ProcessedBytes',
        Dimensions=[
            {'Name': 'LoadBalancer', 'Value': LOAD_BALANCER_NAME}
        ],
        StartTime=start_time,
        EndTime=end_time,
        Period=300,  # 5 minutes
        Statistics=['Average']
    )

    datapoints = response.get('Datapoints', [])
    logger.info("CloudWatch response: %s", json.dumps(datapoints))

    if datapoints:
        avg_load = datapoints[0]['Average']
        logger.info("Average network load in last 5 minutes: %f", avg_load)

        # Example: interpret avg_load as percentage (adjust based on your metric scaling)
        if avg_load > HIGH_THRESHOLD:
            # Scale up: launch new EC2 instance
            instance = ec2.run_instances(
                ImageId=AMI_ID,
                InstanceType=INSTANCE_TYPE,
                KeyName=KEY_NAME,
                SecurityGroupIds=SECURITY_GROUP_IDS,
                SubnetId=SUBNET_ID,
                MinCount=1,
                MaxCount=1
            )
            instance_id = instance['Instances'][0]['InstanceId']
            message = f"Scaling UP: Launched new EC2 instance {instance_id} due to high load ({avg_load}%)."
            logger.warning(message)
            sns.publish(TopicArn=SNS_TOPIC_ARN, Message=message, Subject="EC2 Auto-Scaling Alert")

        elif avg_load < LOW_THRESHOLD:
            # Scale down: terminate one EC2 instance
            instances = ec2.describe_instances(Filters=[{'Name': 'instance-state-name', 'Values': ['running']}])
            if instances['Reservations']:
                instance_id = instances['Reservations'][0]['Instances'][0]['InstanceId']
                ec2.terminate_instances(InstanceIds=[instance_id])
                message = f"Scaling DOWN: Terminated EC2 instance {instance_id} due to low load ({avg_load}%)."
                logger.warning(message)
                sns.publish(TopicArn=SNS_TOPIC_ARN, Message=message, Subject="EC2 Auto-Scaling Alert")
        else:
            logger.info("Load is within normal range. No scaling action taken.")
    else:
        logger.info("No datapoints found for ELB network load.")

    return {
        'statusCode': 200,
        'body': json.dumps('Lambda execution completed')
    }
