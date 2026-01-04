
import os
import boto3
import botocore
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

S3 = boto3.client("s3")
BUCKET_PREFIX = os.getenv("BUCKET_PREFIX", "").strip()  # e.g., "kumar-"

def is_bucket_encrypted(bucket_name: str) -> bool:
    """Return True if default bucket encryption is configured; False otherwise."""
    try:
        enc = S3.get_bucket_encryption(Bucket=bucket_name)
        cfg = enc.get("ServerSideEncryptionConfiguration", {})
        rules = cfg.get("Rules", [])
        if not rules:
            logger.warning("[NO RULES] Bucket '%s' has ServerSideEncryptionConfiguration with no rules.", bucket_name)
            return False

        rule = rules[0].get("ApplyServerSideEncryptionByDefault", {})
        algo = rule.get("SSEAlgorithm", "UNKNOWN")
        kms_key = rule.get("KMSMasterKeyID")
        if kms_key:
            logger.info("[ENCRYPTED] Bucket '%s' uses %s (KMS Key: %s)", bucket_name, algo, kms_key)
        else:
            logger.info("[ENCRYPTED] Bucket '%s' uses %s", bucket_name, algo)
        return True

    except botocore.exceptions.ClientError as e:
        code = e.response.get("Error", {}).get("Code", "")
        if code == "ServerSideEncryptionConfigurationNotFoundError":
            logger.warning("[NOT ENCRYPTED] Bucket '%s' has NO default server-side encryption.", bucket_name)
            return False
        elif code in ("AccessDenied", "AllAccessDisabled", "AuthorizationHeaderMalformed"):
            logger.error("[ACCESS ERROR] Could not check bucket '%s': %s", bucket_name, code)
            return False
        else:
            logger.exception("[UNEXPECTED ERROR] Checking bucket '%s' failed: %s", bucket_name, e)
            return False

def lambda_handler(event, context):
    if not BUCKET_PREFIX:
        logger.error("Environment variable BUCKET_PREFIX is empty. Set it to a prefix like 'kumar-'.")
        return {"error": "BUCKET_PREFIX not set"}

    resp = S3.list_buckets()
    all_buckets = [b["Name"] for b in resp.get("Buckets", [])]
    target_buckets = [b for b in all_buckets if b.startswith(BUCKET_PREFIX)]

    unencrypted = []
    for b in target_buckets:
        if not is_bucket_encrypted(b):
            unencrypted.append(b)

    result = {
        "prefix": BUCKET_PREFIX,
        "matchedBuckets": target_buckets,
        "unencryptedBuckets": unencrypted,
        "unencryptedCount": len(unencrypted),
        "totalBucketsListed": len(all_buckets)
    }

    # Safe single-line logging (no inline f-strings)
    logger.info(
        "Checked %d bucket(s) with prefix '%s'. Unencrypted: %d",
        len(target_buckets),
        BUCKET_PREFIX,
        len(unencrypted)
    )

    # ✅ Return the structured payload so the Test UI shows JSON instead of null
    return result
