import boto3
import os

elbv2 = boto3.client('elbv2')
sns = boto3.client('sns')

TARGET_GROUP_ARN = os.environ.get("TARGET_GROUP_ARN", "arn:aws:elasticloadbalancing:ap-south-1:975050024946:targetgroup/kumartg/b5ebab7b9d0a2579")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "arn:aws:sns:ap-south-1:975050024946:kumarsns.fifo")

def lambda_handler(event, context):
    response = elbv2.describe_target_health(TargetGroupArn=TARGET_GROUP_ARN)
    target_health_descriptions = response['TargetHealthDescriptions']

    unhealthy_targets = []
    for target in target_health_descriptions:
        state = target['TargetHealth']['State']
        if state != 'healthy':
            unhealthy_targets.append(
                f"Target {target['Target']['Id']} is {state} (Reason: {target['TargetHealth'].get('Reason', 'N/A')})"
            )

    if unhealthy_targets:
        message = "Unhealthy targets detected:\n" + "\n".join(unhealthy_targets)
        sns.publish(TopicArn=SNS_TOPIC_ARN, Message=message, Subject="ALB/NLB Health Alert")
        print("SNS alert sent:", message)
    else:
        print("All targets are healthy.")
