"""Agent tool: RAG search over ingested news + uploaded documents (10-K/10-Q/earnings)."""

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.ai.rag import RAGService


class RAGSearchToolInput(BaseModel):
    query: str = Field(description="Natural-language question to search the knowledge base for")
    ticker: str | None = Field(default=None, description="Optional ticker to scope the search")
    source_type: str | None = Field(
        default=None, description="Optional filter: 'news' or 'document' (uploaded filings/reports)"
    )


def build_rag_search_tool(rag_service: RAGService) -> StructuredTool:
    async def _run(query: str, ticker: str | None = None, source_type: str | None = None) -> str:
        hits = await rag_service.retrieve(query, top_k=5, ticker=ticker, source_type=source_type)
        if not hits:
            return "No relevant documents or news found in the knowledge base for this query."
        lines = []
        for i, hit in enumerate(hits, start=1):
            meta = hit.get("metadata", {})
            source = meta.get("source") or meta.get("filename") or "unknown"
            lines.append(f"[{i}] ({source}) {hit['text'][:400]}")
        return "\n\n".join(lines)

    return StructuredTool.from_function(
        name="search_knowledge_base",
        description=(
            "Semantic search over the vector knowledge base, which contains both ingested news "
            "articles and uploaded documents (10-K/10-Q filings, annual reports, earnings decks). "
            "Use this to answer questions like 'what documents mention Apple's Vision Pro?' or to "
            "ground claims in filed/reported source text."
        ),
        coroutine=_run,
        args_schema=RAGSearchToolInput,
    )
