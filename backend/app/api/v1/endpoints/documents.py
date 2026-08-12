"""PDF upload + RAG document search endpoints (annual reports, earnings decks, SEC filings)."""
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import db_session_context, get_db
from app.core.dependencies import get_rag_service
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.logging import get_logger
from app.models.document import DocumentStatus, DocumentType
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DocumentOut,
    DocumentSearchRequest,
    DocumentSearchResponse,
    DocumentUploadResponse,
)
from app.services.ai.pdf_ingestion import PDFIngestionService
from app.services.ai.rag import RAGService
from app.services.ai.vector_store import VectorStoreService

router = APIRouter(prefix="/documents", tags=["documents"])
logger = get_logger(__name__)

UPLOAD_DIR = Path("./uploaded_documents")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def _process_document(document_id: int, storage_path: Path, filename: str, ticker: str | None, doc_type: str, namespace: str) -> None:
    from app.services.ai.embeddings import EmbeddingService

    ingestion_service = PDFIngestionService(VectorStoreService(EmbeddingService()))
    async with db_session_context() as session:
        repo = DocumentRepository(session)
        await repo.update_status(document_id, status=DocumentStatus.PROCESSING.value)

    try:
        chunk_count = await ingestion_service.ingest(
            storage_path, filename=filename, ticker=ticker, doc_type=doc_type, vector_namespace=namespace
        )
        async with db_session_context() as session:
            repo = DocumentRepository(session)
            await repo.update_status(
                document_id,
                status=DocumentStatus.INDEXED.value,
                chunk_count=chunk_count,
                indexed_at=datetime.now(timezone.utc),
            )
        logger.info("Document %s indexed with %d chunks", document_id, chunk_count)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Document %s failed to index", document_id)
        async with db_session_context() as session:
            repo = DocumentRepository(session)
            await repo.update_status(document_id, status=DocumentStatus.FAILED.value, error_message=str(exc))


@router.post("/upload", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    ticker: str | None = Form(default=None),
    doc_type: DocumentType = Form(default=DocumentType.OTHER),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise ValidationAppError("Only PDF files are supported for document upload.")

    namespace = f"doc-{uuid.uuid4().hex}"
    storage_path = UPLOAD_DIR / f"{namespace}.pdf"
    content = await file.read()
    storage_path.write_bytes(content)

    repo = DocumentRepository(db)
    document = await repo.create(
        filename=file.filename,
        ticker=ticker.upper() if ticker else None,
        doc_type=doc_type.value,
        status=DocumentStatus.PENDING.value,
        chunk_count=0,
        vector_namespace=namespace,
        storage_path=str(storage_path),
    )
    await db.flush()
    document_id = document.id

    background_tasks.add_task(
        _process_document, document_id, storage_path, file.filename, ticker, doc_type.value, namespace
    )

    return DocumentUploadResponse(
        id=document_id,
        filename=file.filename,
        ticker=ticker.upper() if ticker else None,
        doc_type=doc_type,
        status=DocumentStatus.PENDING,
        message="Upload accepted; indexing is running in the background.",
    )


@router.get("", response_model=list[DocumentOut])
async def list_documents(ticker: str | None = None, db: AsyncSession = Depends(get_db)) -> list[DocumentOut]:
    repo = DocumentRepository(db)
    rows = await repo.list_all(ticker=ticker)
    return [DocumentOut.model_validate(row) for row in rows]


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: int, db: AsyncSession = Depends(get_db)) -> DocumentOut:
    repo = DocumentRepository(db)
    doc = await repo.get(document_id)
    if doc is None:
        raise NotFoundError(f"Document {document_id} not found")
    return DocumentOut.model_validate(doc)


@router.post("/search", response_model=DocumentSearchResponse)
async def search_documents(
    payload: DocumentSearchRequest, rag_service: RAGService = Depends(get_rag_service)
) -> DocumentSearchResponse:
    hits = await rag_service.retrieve(
        payload.query, top_k=payload.top_k, ticker=payload.ticker, source_type="document"
    )
    results = [
        {
            "text": hit["text"],
            "source": hit["metadata"].get("source", "unknown"),
            "ticker": hit["metadata"].get("ticker") or None,
            "score": hit["score"],
            "metadata": hit["metadata"],
        }
        for hit in hits
    ]
    return DocumentSearchResponse(results=results)
