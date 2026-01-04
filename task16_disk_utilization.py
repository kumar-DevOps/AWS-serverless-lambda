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
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:975050024946:ELBErrorAlerts"

# Threshold
DISK_THRESHOLD = 85  # percent

# Replace with your instance IDs and filesystem/mount path
INSTANCES = [
    {"InstanceId": "i-0de20985395a11e89", "Filesystem": "/dev/xvda1", "MountPath": "/"}
]

def lambda_handler(event, context):
    logger.info("Checking EC2 disk utilization...")

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=5)

    for inst in INSTANCES:
        instance_id = inst["InstanceId"]
        filesystem = inst["Filesystem"]
        mount_path = inst["MountPath"]

        # Fetch disk utilization metric from CloudWatch
        response = cloudwatch.get_metric_statistics(
            Namespace='CWAgent',
            MetricName='disk_used_percent',
            Dimensions=[
                {'Name': 'InstanceId', 'Value': instance_id},
                {'Name': 'Filesystem', 'Value': filesystem},
                {'Name': 'MountPath', 'Value': mount_path}
            ],
            StartTime=start_time,
            EndTime=end_time,
            Period=300,
            Statistics=['Average']
        )

        datapoints = response.get('Datapoints', [])
        logger.info("CloudWatch response for %s: %s", instance_id, json.dumps(datapoints))

        if datapoints:
            avg_usage = datapoints[0]['Average']
            logger.info("Instance %s disk usage: %.2f%%", instance_id, avg_usage)

            if avg_usage > DISK_THRESHOLD:
                message = f"ALERT: EC2 Instance {instance_id} disk usage is {avg_usage:.2f}% (above {DISK_THRESHOLD}%)."
                logger.warning(message)

                sns.publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Message=message,
                    Subject="EC2 Disk Space Alert"
                )
        else:
            logger.info("No datapoints found for instance %s", instance_id)

    return {
        'statusCode': 200,
        'body': json.dumps('Disk utilization check completed')
    }
