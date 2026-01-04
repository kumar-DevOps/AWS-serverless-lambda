import boto3
import json
import logging

# Initialize logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize SNS client
sns = boto3.client('sns')

# Replace with your SNS Topic ARN
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:123456789012:DynamoDBItemChangeAlerts"

def lambda_handler(event, context):
    logger.info("Received event: %s", json.dumps(event))

    # Loop through DynamoDB stream records
    for record in event['Records']:
        if record['eventName'] == 'MODIFY':
            # Extract old and new images
            old_image = record['dynamodb'].get('OldImage', {})
            new_image = record['dynamodb'].get('NewImage', {})
            keys = record['dynamodb'].get('Keys', {})

            # Prepare message
            message = {
                "Event": "DynamoDB Item Updated",
                "TableName": record['eventSourceARN'].split('/')[1],
                "Keys": keys,
                "OldImage": old_image,
                "NewImage": new_image
            }

            # Log the change
            logger.info(f"Item updated: {json.dumps(message, indent=2)}")

            # Send SNS notification
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Message=json.dumps(message, indent=2),
                Subject="DynamoDB Item Change Alert"
            )

    return {
        'statusCode': 200,
        'body': json.dumps('DynamoDB item change processed successfully')
    }
