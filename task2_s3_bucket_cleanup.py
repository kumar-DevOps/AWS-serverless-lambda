import boto3
from datetime import datetime, timezone, timedelta

def lambda_handler(event, context):
    # Initialize S3 client
    s3 = boto3.client('s3')
    
    # Replace with your bucket name
    bucket_name = 'kumar-awsautomation'
    
    # Calculate cutoff date (30 days ago)
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
    
    # List objects in the bucket
    response = s3.list_objects_v2(Bucket=bucket_name)
    
    deleted_files = []
    scanned_files = []
    
    if 'Contents' in response:
        for obj in response['Contents']:
            key = obj['Key']
            last_modified = obj['LastModified']
            
            # Log every file scanned
            print(f"Scanned: {key}, LastModified: {last_modified}")
            scanned_files.append(key)
            
            # Check if file is older than 30 days
            if last_modified < cutoff_date:
                s3.delete_object(Bucket=bucket_name, Key=key)
                deleted_files.append(key)
                print(f"Deleted: {key}")
    
    return {
        'statusCode': 200,
        'body': f"Scanned files: {scanned_files}, Deleted files: {deleted_files}"
    }
