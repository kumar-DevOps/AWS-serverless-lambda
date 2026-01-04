import boto3
import os

ec2 = boto3.client('ec2')

AMI_ID = os.environ.get("AMI_ID", "ami-0f0830156b0a708e3")  # Your AMI
KEY_NAME = os.environ.get("KEY_NAME", "kumar")         # Replace with your key pair
SECURITY_GROUP = os.environ.get("SECURITY_GROUP", "sg-0a71f6966eb04d702")
SUBNET_ID = os.environ.get("SUBNET_ID", "subnet-0c1842aca7dc1b6b0")
INSTANCE_TYPE = os.environ.get("INSTANCE_TYPE", "t2.micro")

def lambda_handler(event, context):
    response = ec2.run_instances(
        ImageId=AMI_ID,
        InstanceType=INSTANCE_TYPE,
        KeyName=KEY_NAME,
        SecurityGroupIds=[SECURITY_GROUP],
        SubnetId=SUBNET_ID,
        MinCount=1,
        MaxCount=1
    )

    new_instance_id = response["Instances"][0]["InstanceId"]
    print(f"New EC2 instance launched from AMI {AMI_ID}: {new_instance_id}")
