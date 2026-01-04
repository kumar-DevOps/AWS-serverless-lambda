
import os
import json
import boto3
from datetime import datetime, timezone, timedelta
from botocore.exceptions import ClientError

EC2 = boto3.client('ec2')

# -------- Configuration via environment variables --------
# NAME_PREFIX: the prefix to match in the 'Name' tag of volumes (default: "kumar-")
# RETENTION_DAYS: days after which snapshots created by this Lambda will be deleted (default: "30")
# EXTRA_TAGS: optional JSON, e.g. {"Project":"DataPlatform","Owner":"Kumaresan"}

def _get_env_prefix():
    return os.getenv("NAME_PREFIX", "kumar-").strip()

def _get_retention_days():
    try:
        return int(os.getenv("RETENTION_DAYS", "30"))
    except ValueError:
        return 30

def _parse_extra_tags():
    raw = os.getenv("EXTRA_TAGS", "").strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [{"Key": k, "Value": str(v)} for k, v in data.items()]
    except Exception:
        print("WARNING: EXTRA_TAGS is not valid JSON. Ignoring.")
        return []

# -------- Volume discovery by Name prefix --------

def _get_volume_name(vol):
    for tag in vol.get("Tags", []):
        if tag.get("Key") == "Name":
            return tag.get("Value", "")
    return ""

def discover_volumes_by_name_prefix(prefix):
    """Return list of (VolumeId, VolumeName) where Name startswith prefix."""
    volumes = []
    paginator = EC2.get_paginator("describe_volumes")
    # We fetch all and filter client-side to avoid wildcard filter uncertainty.
    for page in paginator.paginate():
        for vol in page.get("Volumes", []):
            name = _get_volume_name(vol)
            if name and name.startswith(prefix):
                volumes.append((vol["VolumeId"], name))
    print(f"Discovered {len(volumes)} volumes with Name starting '{prefix}'.")
    return volumes

# -------- Snapshot creation --------

def create_snapshots(target_vols, retention_days, prefix):
    """
    target_vols: list of tuples (VolumeId, VolumeName)
    Tags snapshots so cleanup is safe & scoped to prefix.
    """
    created = []
    now = datetime.now(timezone.utc)
    now_str = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    extra_tags = _parse_extra_tags()

    for vol_id, vol_name in target_vols:
        try:
            desc = f"Auto backup of {vol_name} ({vol_id}) at {now_str}"
            resp = EC2.create_snapshot(VolumeId=vol_id, Description=desc)
            snap_id = resp["SnapshotId"]
            print(f"Created snapshot {snap_id} for volume {vol_name} ({vol_id})")

            # Tag snapshot for safe cleanup scoping
            tags = [
                {"Key": "CreatedBy", "Value": "LambdaEbsBackup"},
                {"Key": "VolumeId", "Value": vol_id},
                {"Key": "VolumeName", "Value": vol_name},
                {"Key": "NamePrefix", "Value": prefix},
                {"Key": "RetentionDays", "Value": str(retention_days)},
                {"Key": "BackupDate", "Value": now_str},
            ] + extra_tags

            EC2.create_tags(Resources=[snap_id], Tags=tags)
            created.append(snap_id)
        except ClientError as e:
            print(f"ERROR: Failed to create snapshot for {vol_name} ({vol_id}): {e}")
    return created

# -------- Snapshot cleanup --------

def list_snapshots_for_prefix(prefix):
    """List snapshots created by this Lambda and tagged for the specified prefix."""
    snaps = []
    next_token = None
    while True:
        kwargs = {
            "OwnerIds": ["self"],
            "Filters": [
                {"Name": "tag:CreatedBy", "Values": ["LambdaEbsBackup"]},
                {"Name": "tag:NamePrefix", "Values": [prefix]},
            ],
        }
        if next_token:
            kwargs["NextToken"] = next_token
        resp = EC2.describe_snapshots(**kwargs)
        snaps.extend(resp.get("Snapshots", []))
        next_token = resp.get("NextToken")
        if not next_token:
            break
    return snaps

def cleanup_old_snapshots(retention_days, prefix):
    deleted = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)

    snapshots = list_snapshots_for_prefix(prefix)
    print(f"Found {len(snapshots)} snapshots created by this Lambda for prefix '{prefix}'.")

    for snap in snapshots:
        start_time = snap.get("StartTime")  # timezone-aware datetime
        snap_id = snap["SnapshotId"]
        if start_time and start_time < cutoff:
            try:
                EC2.delete_snapshot(SnapshotId=snap_id)
                print(f"Deleted snapshot {snap_id} (StartTime={start_time.isoformat()})")
                deleted.append(snap_id)
            except ClientError as e:
                print(f"ERROR: Failed to delete snapshot {snap_id}: {e}")
    return deleted

# -------- Lambda entrypoint --------

def lambda_handler(event, context):
    prefix = _get_env_prefix()
    retention_days = _get_retention_days()

    # Optional: allow runtime routing via event payload
    action = (event.get("action") or "").lower() if isinstance(event, dict) else ""

    target_vols = discover_volumes_by_name_prefix(prefix)

    if action == "cleanup-only":
        deleted = cleanup_old_snapshots(retention_days, prefix)
        summary = {"created": [], "deleted": deleted, "retention_days": retention_days, "prefix": prefix}
        print(f"SUMMARY: {summary}")
        return summary

    # Default: create snapshots, then cleanup
    created = create_snapshots(target_vols, retention_days, prefix)
    deleted = cleanup_old_snapshots(retention_days, prefix)

    summary = {"created": created, "deleted": deleted, "retention_days": retention_days, "prefix": prefix}
    print(f"SUMMARY: {summary}")
    return summary
