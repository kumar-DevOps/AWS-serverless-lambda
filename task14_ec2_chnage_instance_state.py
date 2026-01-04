import boto3
import json
import logging

# Initialize logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize SNS client
sns = boto3.client('sns')

# Replace with your SNS Topic ARN
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:975050024946:ELBErrorAlerts"

def lambda_handler(event, context):
    logger.info("Received event: %s", json.dumps(event))

    # Extract details from the EventBridge event
    detail = event.get('detail', {})
    instance_id = detail.get('instance-id')
    state = detail.get('state')

    if instance_id and state:
        message = f"EC2 Instance {instance_id} has changed state to: {state}"
        logger.info(message)

        # Send SNS notification
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Message=message,
            Subject="EC2 Instance State Change Alert"
        )
    else:
        logger.warning("Event did not contain instance-id or state")

    return {
        'statusCode': 200,
        'body': json.dumps('Notification processed successfully')
    }
