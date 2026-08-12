"""
PDF ingestion: extract text from uploaded annual reports / earnings decks /
SEC filings, chunk with LangChain's `RecursiveCharacterTextSplitter`, embed,
and index into the shared ChromaDB collection under `source_type="document"`.
"""
import uuid
from pathlib import Path

from app.core.logging import get_logger
from app.services.ai.vector_store import VectorStoreService

logger = get_logger(__name__)

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150


def _extract_text(pdf_path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to extract a page from %s: %s", pdf_path, exc)
    return "\n\n".join(pages_text)


def _split_text(text: str) -> list[str]:
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, separators=["\n\n", "\n", ". ", " ", ""]
    )
    return splitter.split_text(text)


class PDFIngestionService:
    def __init__(self, vector_store: VectorStoreService):
        self.vector_store = vector_store

    async def ingest(
        self, pdf_path: Path, *, filename: str, ticker: str | None, doc_type: str, vector_namespace: str
    ) -> int:
        """Extract, chunk, embed, and index a PDF. Returns the number of chunks indexed."""
        text = _extract_text(pdf_path)
        if not text.strip():
            raise ValueError(f"No extractable text found in {filename}")

        chunks = _split_text(text)
        if not chunks:
            raise ValueError(f"Text splitting produced zero chunks for {filename}")

        ids = [str(uuid.uuid4()) for _ in chunks]
        metadatas = [
            {
                "source_type": "document",
                "source": filename,
                "filename": filename,
                "ticker": (ticker or "").upper(),
                "doc_type": doc_type,
                "vector_namespace": vector_namespace,
                "chunk_index": i,
            }
            for i in range(len(chunks))
        ]
        await self.vector_store.add_texts(chunks, metadatas, ids=ids)
        logger.info("Indexed %d chunks from %s (ticker=%s, type=%s)", len(chunks), filename, ticker, doc_type)
        return len(chunks)
