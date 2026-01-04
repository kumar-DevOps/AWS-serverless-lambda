
import os
import json
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

# Configure structured logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment-configurable tag keys/values (with defaults)
DEFAULT_OWNER_TAG = os.environ.get("OWNER_TAG_VALUE", "Platform")
DATE_TAG_KEY = os.environ.get("DATE_TAG_KEY", "LaunchDate")
OWNER_TAG_KEY = os.environ.get("OWNER_TAG_KEY", "Owner")

# EC2 client
ec2 = boto3.client("ec2")


def _current_date_utc() -> str:
    """Return current date in UTC yyyy-mm-dd format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def lambda_handler(event, context):
    """
    Handles EventBridge 'EC2 Instance State-change Notification' events and
    tags the instance when it transitions to the 'running' state.

    Expected event example:
    {
      "detail-type": "EC2 Instance State-change Notification",
      "source": "aws.ec2",
      "detail": {
        "instance-id": "i-083f0e1d3c932f6da",
        "state": "running"
      }
    }
    """
    # Log the raw event for troubleshooting
    try:
        logger.info(json.dumps({"received_event": event}))
    except Exception:
        # In rare cases non-serializable objects may be present
        logger.info("Received event (non-serializable)")

    try:
        # Basic validations
        detail = event.get("detail", {}) if isinstance(event, dict) else {}
        instance_id = detail.get("instance-id")
        state = detail.get("state")
        detail_type = event.get("detail-type")

        if not instance_id:
            msg = {"status": "error", "message": "Missing instance-id in event.detail"}
            logger.error(json.dumps(msg))
            return msg

        # Only tag when instance reaches 'running'
        if detail_type == "EC2 Instance State-change Notification" and state != "running":
            msg = {"status": "skipped", "instance_id": instance_id, "state": state}
            logger.info(json.dumps(msg))
            return msg

        # Prepare tags
        tags = [
            {"Key": DATE_TAG_KEY, "Value": _current_date_utc()},
            {"Key": OWNER_TAG_KEY, "Value": DEFAULT_OWNER_TAG},
        ]

        logger.info(json.dumps({
            "action": "create_tags",
            "instance_id": instance_id,
            "tags": tags
        }))

        # Tag the instance (idempotent for same keys)
        ec2.create_tags(Resources=[instance_id], Tags=tags)

        msg = {"status": "success", "instance_id": instance_id, "tags": tags}
        logger.info(json.dumps(msg))
        return msg

    except ClientError as e:
        # AWS service errors
        logger.exception(f"AWS ClientError while tagging {instance_id}: {e}")
        return {"status": "error", "instance_id": instance_id, "message": str(e)}

    except Exception as e:
        # Unexpected runtime errors
        logger.exception(f"Unexpected error: {e}")
        return {"status": "error", "message": str(e)}
