from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DocumentReviewItem(BaseModel):
    action: str
    stage: str
    comment: Optional[str]
    reviewer_name: Optional[str]
    created_at: datetime


class DocumentDecision(BaseModel):
    comment: Optional[str] = Field(default=None, max_length=1000)


class DocumentRejection(BaseModel):
    comment: str = Field(..., min_length=3, max_length=1000)


class DocumentResponse(BaseModel):
    id: str
    name: str
    area_id: str
    area_name: str
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    file_name: str
    content_type: str
    size_bytes: int
    chunk_count: int
    uploaded_by_id: Optional[str]
    uploaded_by_name: Optional[str] = None
    status: str
    created_at: datetime
    current_reviewer_name: Optional[str] = None
    rejection_reason: Optional[str] = None
    reviews: list[DocumentReviewItem] = []


class DocumentText(BaseModel):
    id: str
    name: str
    file_name: str
    # markdown para MD; text para TXT e DOCX.
    format: str
    content: str


class DocumentSearchRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)
    limit: int = Field(default=5, ge=1, le=10)
    area_id: Optional[str] = None
    category_id: Optional[str] = None


class DocumentSearchResult(BaseModel):
    document_id: str
    document_name: str
    area_name: str
    content: str
    similarity: float


class DocumentSearchResponse(BaseModel):
    results: list[DocumentSearchResult]
