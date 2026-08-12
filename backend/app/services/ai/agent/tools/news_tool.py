"""Agent tool: latest financial news."""

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.news.aggregator import NewsAggregator


class NewsToolInput(BaseModel):
    ticker: str | None = Field(default=None, description="Stock ticker symbol, e.g. AAPL")
    query: str | None = Field(default=None, description="Free-text topic to search for")
    limit: int = Field(default=5, ge=1, le=20)


def build_news_tool(news_aggregator: NewsAggregator) -> StructuredTool:
    async def _run(ticker: str | None = None, query: str | None = None, limit: int = 5) -> str:
        articles = await news_aggregator.get_latest_news(query=query, ticker=ticker, limit=limit)
        if not articles:
            return "No recent news articles found for this query."
        lines = [
            f"- [{a.published_at.date()}] {a.title} (source: {a.source_name}, url: {a.url})"
            for a in articles
        ]
        return "\n".join(lines)

    return StructuredTool.from_function(
        name="get_latest_news",
        description=(
            "Fetch the latest financial news headlines for a ticker or free-text topic, "
            "aggregated and deduplicated across NewsAPI, GNews, Finnhub, MarketAux, and "
            "Financial Modeling Prep. Use this to explain recent stock moves or summarize "
            "coverage of a company."
        ),
        coroutine=_run,
        args_schema=NewsToolInput,
    )
