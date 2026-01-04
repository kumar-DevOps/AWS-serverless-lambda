import boto3
import datetime

def lambda_handler(event, context):
    # IMPORTANT: Replace with the actual region of your S3 bucket
    s3 = boto3.client('s3', region_name='ap-south-1')  # Example: Mumbai region
    bucket_name = "aws-cloudtrail-logs-975050024946-388b075e"

    # Calculate cutoff date (6 months ago)
    cutoff_date = datetime.datetime.utcnow() - datetime.timedelta(days=180)

    # List objects in the bucket
    response = s3.list_objects_v2(Bucket=bucket_name)

    if 'Contents' not in response:
        print("No files found in bucket.")
        return

    for obj in response['Contents']:
        key = obj['Key']
        last_modified = obj['LastModified']

        # Compare with cutoff date
        if last_modified.replace(tzinfo=None) < cutoff_date:
            print(f"Archiving file: {key}, Last Modified: {last_modified}")

            # Change storage class to GLACIER
            s3.copy_object(
                Bucket=bucket_name,
                Key=key,
                CopySource={'Bucket': bucket_name, 'Key': key},
                StorageClass='GLACIER'
            )

            print(f"File {key} moved to Glacier.")
        else:
            print(f"File {key} is recent, skipping.")
