import boto3
import json
import logging
from botocore.exceptions import ClientError

# Initialize logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
s3 = boto3.client('s3')
sns = boto3.client('sns')

# Replace with your SNS Topic ARN
SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:S3PublicBucketAlerts"

def is_bucket_public(bucket_name):
    """Check if bucket has public read/write permissions."""
    try:
        # Check bucket ACL
        acl = s3.get_bucket_acl(Bucket=bucket_name)
        for grant in acl['Grants']:
            grantee = grant.get('Grantee', {})
            if grantee.get('Type') == 'Group':
                uri = grantee.get('URI', '')
                if 'AllUsers' in uri or 'AuthenticatedUsers' in uri:
                    permission = grant.get('Permission')
                    if permission in ['READ', 'WRITE', 'FULL_CONTROL']:
                        return True

        # Check bucket policy
        try:
            policy = s3.get_bucket_policy(Bucket=bucket_name)
            policy_doc = json.loads(policy['Policy'])
            for statement in policy_doc.get('Statement', []):
                principal = statement.get('Principal')
                effect = statement.get('Effect')
                if effect == 'Allow' and (principal == "*" or principal == {"AWS": "*"}):
                    actions = statement.get('Action', [])
                    if isinstance(actions, str):
                        actions = [actions]
                    for action in actions:
                        if "s3:GetObject" in action or "s3:PutObject" in action:
                            return True
        except ClientError as e:
            if e.response['Error']['Code'] != 'NoSuchBucketPolicy':
                logger.error("Error fetching bucket policy for %s: %s", bucket_name, e)

    except ClientError as e:
        logger.error("Error fetching ACL for %s: %s", bucket_name, e)

    return False

def lambda_handler(event, context):
    logger.info("Starting S3 bucket audit...")

    # List all buckets
    response = s3.list_buckets()
    buckets = response['Buckets']

    public_buckets = []

    for bucket in buckets:
        bucket_name = bucket['Name']
        logger.info("Checking bucket: %s", bucket_name)
        if is_bucket_public(bucket_name):
            public_buckets.append(bucket_name)

    if public_buckets:
        message = f"ALERT: The following S3 buckets are publicly accessible: {', '.join(public_buckets)}"
        logger.warning(message)
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Message=message,
            Subject="S3 Public Bucket Alert"
        )
    else:
        logger.info("No public buckets found.")

    return {
        'statusCode': 200,
        'body': json.dumps('S3 bucket audit completed')
    }
