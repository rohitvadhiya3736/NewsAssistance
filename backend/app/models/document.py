"""Uploaded document (10-K/10-Q/earnings/annual report) metadata.

Chunk vectors themselves live in ChromaDB; this table tracks upload/indexing
status and links a document to a ticker for filtered RAG retrieval.
"""
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DocumentType(str, Enum):
    ANNUAL_REPORT = "annual_report"
    EARNINGS_REPORT = "earnings_report"
    SEC_10K = "10-K"
    SEC_10Q = "10-Q"
    SEC_8K = "8-K"
    OTHER = "other"


class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(512))
    ticker: Mapped[str | None] = mapped_column(String(16), nullable=True)
    doc_type: Mapped[str] = mapped_column(String(32), default=DocumentType.OTHER.value)
    status: Mapped[str] = mapped_column(String(16), default=DocumentStatus.PENDING.value)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    vector_namespace: Mapped[str] = mapped_column(String(128))
    storage_path: Mapped[str] = mapped_column(String(1024))
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
