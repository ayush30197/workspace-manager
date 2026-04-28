import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, String, BigInteger, Integer, DateTime
from db import Base

from sqlalchemy import ForeignKey


class UploadSession(Base):
    __tablename__ = "upload_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(100), nullable=False)

    file_name = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    mime_type = Column(String(200))

    object_key = Column(String(1000), nullable=False)
    cos_upload_id = Column(String(500), nullable=True)

    status = Column(String(30), nullable=False, default="INITIATED")

    total_parts = Column(Integer, nullable=False)
    completed_parts = Column(Integer, nullable=False, default=0)

    fingerprint = Column(String(500))

    version = Column(Integer, nullable=False, default=1)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, default=lambda: datetime.now(timezone.utc) + timedelta(hours=24))
    completed_at = Column(DateTime, nullable=True)

class UploadPart(Base):
    __tablename__ = "upload_parts"

    session_id = Column(
        String(36),
        ForeignKey("upload_sessions.id", ondelete="CASCADE"),
        primary_key=True
    )

    part_number = Column(Integer, primary_key=True)

    etag = Column(String(300), nullable=False)

    status = Column(String(20), nullable=False, default="DONE")