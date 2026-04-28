from pydantic import BaseModel


class UploadInitRequest(BaseModel):
    user_id: str
    file_name: str
    file_size: int
    mime_type: str | None = None
    path: str
    fingerprint: str


class UploadInitResponse(BaseModel):
    session_id: str
    status: str
    object_key: str
    chunk_size: int


class UploadStatusResponse(BaseModel):
    session_id: str
    status: str
    file_name: str
    completed_parts: int
    total_parts: int
    uploaded_parts: list[int]

class PartUrlRequest(BaseModel):
    part_number: int


class PartUrlResponse(BaseModel):
    url: str


class PartCompleteRequest(BaseModel):
    part_number: int