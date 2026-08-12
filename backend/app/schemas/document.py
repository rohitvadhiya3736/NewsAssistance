"""Pydantic schemas for PDF document upload / RAG indexing."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.document import DocumentStatus, DocumentType


class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    ticker: str | None
    doc_type: DocumentType
    status: DocumentStatus
    message: str


class DocumentOut(BaseModel):
    id: int
    filename: str
    ticker: str | None
    doc_type: str
    status: str
    chunk_count: int
    uploaded_at: datetime
    indexed_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    ticker: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class DocumentChunkResult(BaseModel):
    text: str
    source: str
    ticker: str | None = None
    score: float
    metadata: dict = Field(default_factory=dict)


class DocumentSearchResponse(BaseModel):
    results: list[DocumentChunkResult]
