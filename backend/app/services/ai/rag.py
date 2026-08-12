"""
Retrieval-Augmented Generation over the shared ChromaDB store (news +
uploaded filings/reports), built with LangChain primitives: a prompt
template, the LLM wrapper, and an output parser wired into a runnable
chain. Retrieval itself goes through `VectorStoreService` (see
vector_store.py) so news ingestion and PDF ingestion share one index.
"""
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.ai.vector_store import VectorStoreService

logger = get_logger(__name__)
settings = get_settings()

RAG_SYSTEM_PROMPT = """You are a financial research assistant. Answer the \
user's question using ONLY the provided context excerpts (news articles and \
company documents). Cite each fact using the bracketed source number, e.g. \
[1], [2]. If the context does not contain enough information to answer, say \
so explicitly rather than guessing.

Never present speculation as fact. If the question asks for a forecast or \
recommendation, make clear that any such view is not financial advice.

Context:
{context}

Question: {question}

Answer (with inline [n] citations):"""


class RAGService:
    def __init__(self, vector_store: VectorStoreService):
        self.vector_store = vector_store
        self._llm = None

    def _lazy_llm(self):
        if self._llm is not None:
            return self._llm
        provider = (settings.llm_provider or "").lower()
        try:
            if provider == "anthropic" and settings.anthropic_api_key:
                from langchain_anthropic import ChatAnthropic

                self._llm = ChatAnthropic(
                    model="claude-haiku-4-5-20251001", api_key=settings.anthropic_api_key, temperature=0.1
                )
            elif provider == "ollama":
                # Local model via https://ollama.com — no API key/billing.
                from langchain_ollama import ChatOllama

                self._llm = ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0.1)
            elif provider == "openai" and settings.openai_api_key:
                from langchain_openai import ChatOpenAI

                self._llm = ChatOpenAI(
                    model=settings.openai_chat_model, api_key=settings.openai_api_key, temperature=0.1
                )
            else:
                logger.warning(
                    "No usable LLM configured (LLM_PROVIDER=%s); RAG will return retrieved context "
                    "without synthesis.",
                    settings.llm_provider,
                )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to initialize LLM client: %s", exc)
        return self._llm

    async def retrieve(
        self, query: str, top_k: int = 5, ticker: str | None = None, source_type: str | None = None
    ) -> list[dict[str, Any]]:
        return await self.vector_store.similarity_search(query, top_k=top_k, ticker=ticker, source_type=source_type)

    def _format_context(self, hits: list[dict[str, Any]]) -> str:
        lines = []
        for i, hit in enumerate(hits, start=1):
            meta = hit.get("metadata", {})
            source = meta.get("source") or meta.get("url") or meta.get("filename", "unknown source")
            lines.append(f"[{i}] ({source}) {hit['text'][:800]}")
        return "\n\n".join(lines) if lines else "No relevant context found."

    async def answer(
        self, question: str, top_k: int = 5, ticker: str | None = None, source_type: str | None = None
    ) -> dict[str, Any]:
        hits = await self.retrieve(question, top_k=top_k, ticker=ticker, source_type=source_type)
        context = self._format_context(hits)
        llm = self._lazy_llm()

        if llm is None:
            return {
                "answer": (
                    "LLM is not configured (missing OPENAI_API_KEY/ANTHROPIC_API_KEY). "
                    "Here is the most relevant retrieved context:\n\n" + context
                ),
                "sources": hits,
            }

        from langchain_core.messages import HumanMessage, SystemMessage

        prompt = RAG_SYSTEM_PROMPT.format(context=context, question=question)
        try:
            response = await llm.ainvoke([SystemMessage(content="You are a precise, citation-driven financial analyst."), HumanMessage(content=prompt)])
            answer_text = response.content if hasattr(response, "content") else str(response)
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM call failed in RAG answer(): %s", exc)
            answer_text = "The language model call failed; returning retrieved context only:\n\n" + context

        return {"answer": answer_text, "sources": hits}
