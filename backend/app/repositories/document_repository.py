"""Data access for uploaded document metadata."""
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document


class DocumentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **fields) -> Document:
        doc = Document(**fields)
        self.session.add(doc)
        await self.session.flush()
        return doc

    async def get(self, document_id: int) -> Document | None:
        return await self.session.get(Document, document_id)

    async def update_status(
        self,
        document_id: int,
        *,
        status: str,
        chunk_count: int | None = None,
        error_message: str | None = None,
        indexed_at=None,
    ) -> None:
        doc = await self.get(document_id)
        if doc is None:
            return
        doc.status = status
        if chunk_count is not None:
            doc.chunk_count = chunk_count
        if error_message is not None:
            doc.error_message = error_message
        if indexed_at is not None:
            doc.indexed_at = indexed_at

    async def list_all(self, ticker: str | None = None, limit: int = 50) -> Sequence[Document]:
        stmt = select(Document).order_by(Document.uploaded_at.desc()).limit(limit)
        if ticker:
            stmt = stmt.where(Document.ticker == ticker.upper())
        result = await self.session.execute(stmt)
        return result.scalars().all()
