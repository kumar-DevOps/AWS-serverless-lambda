import boto3
import datetime
import os

# Environment variables (set these in Lambda console)
SNS_TOPIC_ARN = os.environ['SNS_TOPIC_ARN']   # e.g. arn:aws:sns:ap-south-1:975050024946:kumarawsbilling
THRESHOLD = float(os.environ.get('THRESHOLD', 50.0))  # default $50

def lambda_handler(event, context):
    # CloudWatch billing metrics are only available in us-east-1
    cloudwatch = boto3.client('cloudwatch', region_name='us-east-1')
    sns = boto3.client('sns')

    # Use a 3-day window to ensure datapoints are captured
    end_time = datetime.datetime.utcnow()
    start_time = end_time - datetime.timedelta(days=3)

    # Retrieve AWS billing metric
    response = cloudwatch.get_metric_statistics(
        Namespace='AWS/Billing',
        MetricName='EstimatedCharges',
        Dimensions=[{'Name': 'Currency', 'Value': 'USD'}],
        StartTime=start_time,
        EndTime=end_time,
        Period=86400,  # 1 day
        Statistics=['Maximum']
    )

    datapoints = response.get('Datapoints', [])
    if datapoints:
        # Sort datapoints by timestamp to get the latest
        latest = sorted(datapoints, key=lambda x: x['Timestamp'], reverse=True)[0]
        amount = latest['Maximum']
        print(f"Latest billing amount: ${amount}")

        # Compare with threshold
        if amount > THRESHOLD:
            message = f"ALERT: AWS billing exceeded threshold! Current amount: ${amount}"
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Message=message,
                Subject="High AWS Billing Alert"
            )
            print("SNS notification sent.")
        else:
            print("Billing is within threshold.")
    else:
        print("No billing data available.")
