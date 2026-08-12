"""
The LangChain tool-calling financial agent.

Wires the 7 required tools (news, quotes, technical indicators, fundamentals,
RAG search, sentiment, price prediction) into `langchain.agents.create_agent`
— LangChain's LangGraph-based tool-calling agent runtime (the successor to
the older `create_tool_calling_agent` + `AgentExecutor` pair). The LLM
decides which tool(s) to call — zero, one, or several in sequence — before
composing a final structured, cited answer.

If no LLM API key is configured, `chat()` degrades to a direct single-tool
heuristic router (keyword-based) so the API still returns a useful answer
rather than a hard failure — clearly logged as degraded mode.
"""
import re
from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.chat import ChatMessage, Citation, ToolCallTrace
from app.services.ai.agent.tools.fundamentals_tool import build_fundamentals_tool
from app.services.ai.agent.tools.news_tool import build_news_tool
from app.services.ai.agent.tools.prediction_tool import build_prediction_tool
from app.services.ai.agent.tools.rag_search_tool import build_rag_search_tool
from app.services.ai.agent.tools.sentiment_tool import build_sentiment_tool
from app.services.ai.agent.tools.stock_quote_tool import build_stock_quote_tool
from app.services.ai.agent.tools.technical_indicator_tool import build_technical_indicator_tool
from app.services.ai.rag import RAGService
from app.services.ai.sentiment import SentimentAnalyzer
from app.services.ml.predict import PredictionService
from app.services.news.aggregator import NewsAggregator
from app.services.stocks.aggregator import StockAggregator

logger = get_logger(__name__)
settings = get_settings()

SYSTEM_PROMPT = """You are a financial research assistant embedded in a \
trading-desk-style dashboard. You have tools for: latest news, live stock \
quotes, technical indicators, company fundamentals, a RAG knowledge-base \
search (news + uploaded filings/reports), FinBERT sentiment analysis, and a \
next-session direction prediction model.

Rules:
1. Decide which tools (if any) are needed to answer the user's question. \
Call them before answering — don't guess at data you can look up.
2. For "why did X move" questions, pull news + sentiment + quote.
3. For "should I buy/sell" questions, pull quote + fundamentals + technical \
indicators + prediction, present the data, and explicitly state you cannot \
give investment advice — describe trade-offs neutrally and let the user decide.
4. For document questions ("what do filings say about..."), use the RAG \
search tool.
5. For comparisons, call the relevant tools once per entity being compared.
6. Cite sources (article titles/URLs, filing names, or "model prediction") \
inline in your final answer.
7. ALWAYS state that predictions/technical signals are probabilistic and \
not financial advice, whenever you reference the prediction tool or give \
any buy/sell framing.
8. Be concise and structured. Prefer short paragraphs or bullet points over \
walls of text.
"""

_URL_RE = re.compile(r"https?://\S+")


class _NoLLMConfigured(Exception):
    """Raised by `FinancialAgent._build_llm` when the configured provider is
    missing required config (key/provider name) — expected/recoverable, as
    opposed to the provider client raising mid-call."""


class FinancialAgent:
    def __init__(
        self,
        news_aggregator: NewsAggregator,
        stock_aggregator: StockAggregator,
        rag_service: RAGService,
        sentiment_analyzer: SentimentAnalyzer,
        prediction_service: PredictionService,
    ):
        self.news_aggregator = news_aggregator
        self.stock_aggregator = stock_aggregator
        self.rag_service = rag_service
        self.sentiment_analyzer = sentiment_analyzer
        self.prediction_service = prediction_service
        self._graph = None
        # Distinguishes *why* degraded mode is active, so the response can
        # say something more useful than a blanket "no key configured" even
        # when a key IS set but invalid/rate-limited/etc.
        self._degraded_reason: str | None = None

    def _build_tools(self):
        return [
            build_news_tool(self.news_aggregator),
            build_stock_quote_tool(self.stock_aggregator),
            build_technical_indicator_tool(self.stock_aggregator),
            build_fundamentals_tool(self.stock_aggregator),
            build_rag_search_tool(self.rag_service),
            build_sentiment_tool(self.sentiment_analyzer, self.news_aggregator),
            build_prediction_tool(self.prediction_service),
        ]

    def _build_llm(self):
        """Constructs the chat model for `settings.llm_provider`.

        Raises `_NoLLMConfigured` (with a human-readable reason) instead of
        returning `None` directly, so `_lazy_graph`'s single `except` below
        can log + set `_degraded_reason` in one place for every failure mode
        (missing key, unknown provider, unreachable Ollama daemon, etc.)."""
        provider = (settings.llm_provider or "").lower()

        if provider == "anthropic":
            if not settings.anthropic_api_key:
                raise _NoLLMConfigured("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set")
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(model="claude-sonnet-5", api_key=settings.anthropic_api_key, temperature=0.1)

        if provider == "ollama":
            # Local model via https://ollama.com — no API key/billing. Requires
            # the Ollama daemon running and `settings.ollama_model` pulled
            # (`ollama pull llama3.1:8b`); see backend/README.md.
            from langchain_ollama import ChatOllama

            return ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0.1)

        if provider == "openai":
            if not settings.openai_api_key:
                raise _NoLLMConfigured("LLM_PROVIDER=openai but OPENAI_API_KEY is not set")
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(model=settings.openai_chat_model, api_key=settings.openai_api_key, temperature=0.1)

        raise _NoLLMConfigured(
            f"LLM_PROVIDER={settings.llm_provider!r} is not recognized (use openai, anthropic, or ollama)"
        )

    def _lazy_graph(self):
        """Builds (once) the LangGraph tool-calling agent via `create_agent`.

        Returns `None` (triggering degraded mode) if no LLM is configured/
        reachable or graph construction fails for any reason."""
        if self._graph is not None:
            return self._graph
        try:
            from langchain.agents import create_agent

            llm = self._build_llm()
            tools = self._build_tools()
            self._graph = create_agent(model=llm, tools=tools, system_prompt=SYSTEM_PROMPT)
        except _NoLLMConfigured as exc:
            logger.warning("Agent running in degraded keyword-routing mode: %s", exc)
            self._degraded_reason = str(exc)
            self._graph = None
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to initialize LangChain agent graph: %s", exc)
            self._degraded_reason = f"LLM client initialization failed: {exc}"
            self._graph = None
        return self._graph

    def _history_to_langchain(self, history: list[ChatMessage]):
        from langchain_core.messages import AIMessage, HumanMessage

        messages = []
        for msg in history[-10:]:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            else:
                messages.append(AIMessage(content=msg.content))
        return messages

    async def chat(self, message: str, history: list[ChatMessage] | None = None) -> dict[str, Any]:
        history = history or []
        graph = self._lazy_graph()

        if graph is None:
            return await self._degraded_chat(message)

        from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

        messages = self._history_to_langchain(history) + [HumanMessage(content=message)]

        try:
            result = await graph.ainvoke({"messages": messages})
        except Exception as exc:  # noqa: BLE001
            logger.exception("Agent execution failed: %s", exc)
            self._degraded_reason = f"the LLM call failed: {exc}"
            return await self._degraded_chat(message)

        result_messages = result.get("messages", [])

        # The final answer is the content of the last AIMessage.
        answer = ""
        for m in reversed(result_messages):
            if isinstance(m, AIMessage) and m.content:
                answer = m.content if isinstance(m.content, str) else str(m.content)
                break

        # Map tool_call_id -> {name, args} from every AIMessage's tool_calls
        # so each ToolMessage (the tool's result) can be paired with its
        # originating call for a full trace.
        call_index: dict[str, dict[str, Any]] = {}
        for m in result_messages:
            if isinstance(m, AIMessage):
                for tc in m.tool_calls or []:
                    call_index[tc["id"]] = tc

        tool_calls: list[ToolCallTrace] = []
        citations: list[Citation] = []
        for m in result_messages:
            if not isinstance(m, ToolMessage):
                continue
            call = call_index.get(m.tool_call_id, {})
            tool_name = m.name or call.get("name", "unknown_tool")
            args = call.get("args", {}) or {}
            output = str(m.content)
            tool_calls.append(ToolCallTrace(tool=tool_name, input=args, output_summary=output[:300]))

            for url in _URL_RE.findall(output):
                citations.append(Citation(label=tool_name, url=url, source_type="news"))
            if tool_name == "search_knowledge_base":
                citations.append(Citation(label="Knowledge base document", source_type="document"))
            if tool_name == "predict_next_session_direction":
                citations.append(Citation(label="ML prediction model", source_type="model"))

        return {
            "answer": answer,
            "citations": citations,
            "tool_calls": tool_calls,
            "generated_at": datetime.now(timezone.utc),
        }

    async def _degraded_chat(self, message: str) -> dict[str, Any]:
        """No-LLM fallback: route on keywords to the single most relevant
        tool and return its raw output, clearly labeled as degraded mode."""
        lowered = message.lower()
        ticker_match = re.search(r"\b[A-Z]{1,5}\b", message)
        ticker = ticker_match.group(0) if ticker_match else None

        tool_calls: list[ToolCallTrace] = []
        reason = self._degraded_reason or "the LLM is unavailable"
        answer_parts = [
            f"[Degraded mode: {reason} — this is a direct tool lookup rather than a reasoned answer.]"
        ]

        if any(k in lowered for k in ("predict", "forecast", "direction")) and ticker:
            tool = build_prediction_tool(self.prediction_service)
            output = await tool.coroutine(ticker=ticker)
            answer_parts.append(output)
            tool_calls.append(ToolCallTrace(tool=tool.name, input={"ticker": ticker}, output_summary=output[:300]))
        elif any(k in lowered for k in ("sentiment",)) and ticker:
            tool = build_sentiment_tool(self.sentiment_analyzer, self.news_aggregator)
            output = await tool.coroutine(ticker=ticker)
            answer_parts.append(output)
            tool_calls.append(ToolCallTrace(tool=tool.name, input={"ticker": ticker}, output_summary=output[:300]))
        elif ticker:
            tool = build_news_tool(self.news_aggregator)
            output = await tool.coroutine(ticker=ticker, limit=5)
            answer_parts.append(output)
            tool_calls.append(ToolCallTrace(tool=tool.name, input={"ticker": ticker}, output_summary=output[:300]))
        elif self._degraded_reason and "is not set" in self._degraded_reason:
            answer_parts.append(
                "Set LLM_PROVIDER + the matching key (OPENAI_API_KEY/ANTHROPIC_API_KEY), or set "
                "LLM_PROVIDER=ollama with a local model running, for full conversational answers."
            )
        else:
            answer_parts.append(
                "Couldn't identify a ticker or route this to a specific tool. Check the backend logs "
                "for the full LLM error and verify your provider config/billing status."
            )

        return {
            "answer": "\n\n".join(answer_parts),
            "citations": [],
            "tool_calls": tool_calls,
            "generated_at": datetime.now(timezone.utc),
        }
