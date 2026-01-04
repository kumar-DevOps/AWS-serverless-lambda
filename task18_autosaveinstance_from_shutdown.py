import boto3
import datetime
import os

ec2 = boto3.client('ec2')
s3 = boto3.client('s3')

S3_BUCKET = os.environ.get("S3_BUCKET", "kumar-awsautomation")

def lambda_handler(event, context):
    print("Received event:", event)

    # Defensive check: ensure 'detail' exists
    if "detail" not in event or "instance-id" not in event["detail"]:
        print("Event does not contain EC2 instance details. Skipping.")
        return

    instance_id = event['detail']['instance-id']
    print(f"Instance {instance_id} is shutting down. Starting backup...")

    # Step 1: Create snapshot of all volumes attached to the instance
    reservations = ec2.describe_instances(InstanceIds=[instance_id])['Reservations']
    if not reservations:
        print(f"No reservations found for instance {instance_id}")
        return

    volumes = reservations[0]['Instances'][0]['BlockDeviceMappings']

    for vol in volumes:
        if 'Ebs' in vol:
            volume_id = vol['Ebs']['VolumeId']
            snapshot = ec2.create_snapshot(
                VolumeId=volume_id,
                Description=f"Autosave snapshot before shutdown of {instance_id}"
            )
            print(f"Created snapshot {snapshot['SnapshotId']} for volume {volume_id}")

    # Step 2: Save metadata to S3
    backup_name = f"{instance_id}_state_{datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')}.txt"
    metadata = f"Instance {instance_id} terminated at {datetime.datetime.utcnow().isoformat()}"
    
    s3.put_object(Bucket=S3_BUCKET, Key=backup_name, Body=metadata)
    print(f"Saved instance state metadata to S3: {backup_name}")
