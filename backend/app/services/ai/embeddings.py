"""
Embedding generation via `sentence-transformers` (default: all-MiniLM-L6-v2 —
384-dim, fast, strong general-purpose retrieval quality). Falls back to
OpenAI embeddings if configured and sentence-transformers isn't installed,
so the RAG pipeline degrades gracefully rather than hard-failing.
"""
import asyncio

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class EmbeddingService:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.sentence_transformer_model
        self._model = None
        self._load_failed = False

    def _lazy_load(self):
        if self._model is not None or self._load_failed:
            return
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            logger.info("Loaded sentence-transformer model: %s", self.model_name)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Could not load sentence-transformers model (%s): %s", self.model_name, exc
            )
            self._load_failed = True

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        self._lazy_load()
        if self._model is not None:
            return await asyncio.to_thread(self._embed_with_model, texts)
        return await self._embed_with_openai_fallback(texts)

    def _embed_with_model(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [v.tolist() for v in vectors]

    async def _embed_with_openai_fallback(self, texts: list[str]) -> list[list[float]]:
        if not settings.openai_api_key:
            logger.error("No embedding backend available (sentence-transformers failed, no OpenAI key)")
            return [[0.0] * 384 for _ in texts]
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key)
            response = await client.embeddings.create(
                model=settings.openai_embedding_model, input=texts
            )
            return [d.embedding for d in response.data]
        except Exception as exc:  # noqa: BLE001
            logger.exception("OpenAI embedding fallback failed: %s", exc)
            return [[0.0] * 384 for _ in texts]

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self.embed([text])
        return vectors[0] if vectors else []
