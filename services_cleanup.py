from datetime import datetime, timezone

from sqlalchemy.orm import Session

from models import UploadSession
from s3_client import get_s3_client, IBM_BUCKET


def cleanup_stale_uploads(db: Session):

    now = datetime.now(timezone.utc)

    stale_sessions = db.query(UploadSession).filter(
        UploadSession.status.in_(["INITIATED", "UPLOADING", "COMPLETING"]),
        UploadSession.expires_at < now
    ).all()

    if not stale_sessions:
        return

    s3 = get_s3_client()

    for session in stale_sessions:

        # try to claim (atomic update)
        updated = db.query(UploadSession).filter(
            UploadSession.id == session.id,
            UploadSession.status.in_(["INITIATED", "UPLOADING", "COMPLETING"])
        ).update({
            "status": "EXPIRED"
        })

        db.commit()

        if updated == 0:
            continue  # another pod took it

        try:
            s3.abort_multipart_upload(
                Bucket=IBM_BUCKET,
                Key=session.object_key,
                UploadId=session.cos_upload_id
            )
        except Exception:
            pass  # ignore errors (already deleted etc.)