import boto3
import datetime

EC2_INSTANCE_ID = "i-083f0e1d3c932f6da"
S3_BUCKET = "kumar-awsautomation"   # Hardcoded bucket name

def lambda_handler(event, context):
    s3 = boto3.client('s3')

    kumar = f"backup_{datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')}.zip"

    # Simulate backup file creation
    with open(f"/tmp/{kumar}", "w") as f:
        f.write("Simulated backup content")

    s3.upload_file(f"/tmp/{kumar}", S3_BUCKET, kumar)
    print(f"Uploaded {kumar} to S3 bucket {S3_BUCKET}")

    # Cleanup old backups (>30 days)
    cutoff_date = datetime.datetime.utcnow() - datetime.timedelta(days=30)
    response = s3.list_objects_v2(Bucket=S3_BUCKET)

    if 'Contents' in response:
        for obj in response['Contents']:
            key = obj['Key']
            last_modified = obj['LastModified']

            if last_modified.replace(tzinfo=None) < cutoff_date:
                s3.delete_object(Bucket=S3_BUCKET, Key=key)
                print(f"Deleted old backup: {key}")
