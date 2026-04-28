import math

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from db import get_db
from s3_client import get_s3_client, IBM_BUCKET
from models import UploadSession, UploadPart
from schemas import (
    UploadInitRequest,
    UploadInitResponse,
    UploadStatusResponse,
    PartUrlRequest,
    PartUrlResponse,
    PartCompleteRequest
)
router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/init", response_model=UploadInitResponse)
def init_upload(payload: UploadInitRequest, db: Session = Depends(get_db)):

    object_key = f"{payload.path.rstrip('/')}/{payload.file_name}"

    chunk_size = 8 * 1024 * 1024
    total_parts = math.ceil(payload.file_size / chunk_size)

    s3 = get_s3_client()

    try:
        cos_resp = s3.create_multipart_upload(
            Bucket="ayush-test-bucket",
            Key=object_key,
            ContentType=payload.mime_type or "application/octet-stream"
        )

        cos_upload_id = cos_resp["UploadId"]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"COS init failed: {str(e)}")

    try:
        row = UploadSession(
            user_id=payload.user_id,
            file_name=payload.file_name,
            file_size=payload.file_size,
            mime_type=payload.mime_type,
            object_key=object_key,
            cos_upload_id=cos_upload_id,
            status="INITIATED",
            total_parts=total_parts,
            fingerprint=payload.fingerprint
        )

        db.add(row)
        db.commit()
        db.refresh(row)

        return UploadInitResponse(
            session_id=str(row.id),
            status=row.status,
            object_key=row.object_key,
            chunk_size=chunk_size
        )

    except Exception as e:
        # DB failed after COS upload creation -> abort orphan upload
        try:
            s3.abort_multipart_upload(
                Bucket="ayush-test-bucket",
                Key=object_key,
                UploadId=cos_upload_id
            )
        except:
            pass

        raise HTTPException(status_code=500, detail=f"DB save failed: {str(e)}")


@router.get("/{session_id}/status", response_model=UploadStatusResponse)
def get_status(session_id: str, db: Session = Depends(get_db)):

    row = db.query(UploadSession).filter(
        UploadSession.id == session_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Upload not found")

    parts = db.query(UploadPart.part_number).filter(UploadPart.session_id==session_id).order_by(UploadPart.part_number.asc()).all()

    uploaded_parts = [p[0] for p in parts]

    return UploadStatusResponse(
        session_id=str(row.id),
        status=row.status,
        file_name=row.file_name,
        completed_parts=row.completed_parts,
        total_parts=row.total_parts,
        uploaded_parts=uploaded_parts
    )

@router.post("/{session_id}/part-url", response_model=PartUrlResponse)
def get_part_url(
    session_id: str,
    payload: PartUrlRequest,
    db: Session = Depends(get_db)
):
    row = db.query(UploadSession).filter(
        UploadSession.id == session_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Upload not found")

    if row.status not in ["INITIATED", "UPLOADING"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot upload in status {row.status}"
        )

    if payload.part_number < 1 or payload.part_number > row.total_parts:
        raise HTTPException(
            status_code=400,
            detail="Invalid part number"
        )

    existing = db.query(UploadPart).filter(
        UploadPart.session_id == session_id,
        UploadPart.part_number == payload.part_number
    ).first()

    if existing:
        return PartUrlResponse(url="already uploaded")

    s3 = get_s3_client()

    url = s3.generate_presigned_url(
        ClientMethod="upload_part",
        Params={
            "Bucket": "ayush-test-bucket",
            "Key": row.object_key,
            "UploadId": row.cos_upload_id,
            "PartNumber": payload.part_number
        },
        ExpiresIn=3600
    )

    return PartUrlResponse(url=url)

@router.post("/{session_id}/part-complete")
def mark_part_complete(
    session_id: str,
    payload: PartCompleteRequest,
    db: Session = Depends(get_db)
):
    print("s")
    row = db.query(UploadSession).filter(
        UploadSession.id == session_id
    ).first()
    print("a success till here")
    if not row:
        raise HTTPException(status_code=404, detail="Upload not found")

    s3 = get_s3_client()

    print("hissdadas success till here")

    # 🔥 fetch actual parts from COS
    parts_resp = s3.list_parts(
        Bucket=IBM_BUCKET,
        Key=row.object_key,
        UploadId=row.cos_upload_id
    )

    print("hi success till here")

    actual_etag = None

    for part in parts_resp.get("Parts", []):
        if part["PartNumber"] == payload.part_number:
            actual_etag = part["ETag"]
            break

    if not actual_etag:
        raise HTTPException(
            status_code=400,
            detail="Part not found in COS"
        )

    existing = db.query(UploadPart).filter(
        UploadPart.session_id == session_id,
        UploadPart.part_number == payload.part_number
    ).first()

    print("success till here")

    if not existing:
        part = UploadPart(
            session_id=session_id,
            part_number=payload.part_number,
            etag=actual_etag
        )
        db.add(part)

        row.completed_parts += 1

    db.commit()

    return {"message": "saved"}

@router.post("/{session_id}/complete")
def complete_upload(
    session_id: str,
    db: Session = Depends(get_db)
):
    row = db.query(UploadSession).filter(
        UploadSession.id == session_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Upload not found")

    # already completed
    if row.status == "COMPLETED":
        return {"message": "already completed"}

    # another pod is completing
    if row.status == "COMPLETING":
        return {"message": "completion in progress"}

    # atomic claim
    updated = db.query(UploadSession).filter(
        UploadSession.id == session_id,
        UploadSession.status.in_(["INITIATED", "UPLOADING"])
    ).update({
        "status": "COMPLETING"
    })

    db.commit()

    if updated == 0:
        return {"message": "cannot complete"}

    # reload row
    row = db.query(UploadSession).filter(
        UploadSession.id == session_id
    ).first()

    # fetch parts ordered
    parts = db.query(UploadPart).filter(
        UploadPart.session_id == session_id
    ).order_by(UploadPart.part_number.asc()).all()

    if not parts:
        row.status = "FAILED"
        db.commit()
        raise HTTPException(status_code=400, detail="No parts uploaded")

    if len(parts) != row.total_parts:
        row.status = "UPLOADING"  # revert claim
        db.commit()

        raise HTTPException(
            status_code=400,
            detail=f"Only {len(parts)} of {row.total_parts} parts uploaded"
        )

    multipart_parts = []

    for p in parts:
        multipart_parts.append({
            "ETag": p.etag,
            "PartNumber": p.part_number
        })

    s3 = get_s3_client()

    try:

        s3.complete_multipart_upload(
            Bucket="ayush-test-bucket",
            Key=row.object_key,
            UploadId=row.cos_upload_id,
            MultipartUpload={
                "Parts": multipart_parts
            }
        )
        row.status = "COMPLETED"
        row.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {"message": "completed"}

    except Exception as e:
        row.status = "FAILED"
        db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Completion failed: {str(e)}"
        )