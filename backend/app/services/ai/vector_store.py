"""
ChromaDB-backed vector store for both ingested news and uploaded documents
(annual reports / earnings decks / SEC filings). A single collection is used
with a `source_type` metadata field (`news` | `document`) plus `ticker` for
filtered retrieval, so the RAG tool can search across both seamlessly or
scope to one.

Connects to a standalone Chroma server (see docker-compose `chromadb`
service) via `HttpClient`, falling back to a local persistent client for
non-Docker development.
"""
import uuid
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.ai.embeddings import EmbeddingService

logger = get_logger(__name__)
settings = get_settings()


class VectorStoreService:
    def __init__(self, embedding_service: EmbeddingService):
        self.embedding_service = embedding_service
        self._client = None
        self._collection = None

    def _lazy_client(self):
        if self._client is not None:
            return self._client
        import chromadb

        try:
            self._client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            self._client.heartbeat()
            logger.info("Connected to ChromaDB server at %s:%s", settings.chroma_host, settings.chroma_port)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Could not reach ChromaDB server (%s), falling back to local persistent client: %s",
                settings.chroma_host,
                exc,
            )
            self._client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        return self._client

    def _get_collection(self):
        if self._collection is not None:
            return self._collection
        client = self._lazy_client()
        self._collection = client.get_or_create_collection(
            name=settings.chroma_collection, metadata={"hnsw:space": "cosine"}
        )
        return self._collection

    async def add_texts(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]],
        ids: list[str] | None = None,
    ) -> list[str]:
        if not texts:
            return []
        ids = ids or [str(uuid.uuid4()) for _ in texts]
        embeddings = await self.embedding_service.embed(texts)
        collection = self._get_collection()
        collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        return ids

    async def similarity_search(
        self,
        query: str,
        top_k: int = 5,
        ticker: str | None = None,
        source_type: str | None = None,
    ) -> list[dict[str, Any]]:
        query_embedding = await self.embedding_service.embed_query(query)
        if not query_embedding:
            return []

        where: dict[str, Any] = {}
        conditions = []
        if ticker:
            conditions.append({"ticker": ticker.upper()})
        if source_type:
            conditions.append({"source_type": source_type})
        if len(conditions) == 1:
            where = conditions[0]
        elif len(conditions) > 1:
            where = {"$and": conditions}

        collection = self._get_collection()
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where or None,
        )

        hits = []
        docs = (results.get("documents") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        for doc, meta, distance in zip(docs, metas, distances, strict=False):
            hits.append({"text": doc, "metadata": meta, "score": 1 - distance})
        return hits

    async def delete_by_document(self, vector_namespace: str) -> None:
        collection = self._get_collection()
        collection.delete(where={"vector_namespace": vector_namespace})
