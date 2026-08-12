"""Agent tool: FinBERT sentiment analysis over a ticker's recent news or arbitrary text."""

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.ai.sentiment import SentimentAnalyzer
from app.services.news.aggregator import NewsAggregator


class SentimentToolInput(BaseModel):
    ticker: str | None = Field(default=None, description="Ticker to analyze recent news sentiment for")
    text: str | None = Field(default=None, description="Arbitrary text to analyze instead of ticker news")


def build_sentiment_tool(sentiment_analyzer: SentimentAnalyzer, news_aggregator: NewsAggregator) -> StructuredTool:
    async def _run(ticker: str | None = None, text: str | None = None) -> str:
        if text:
            results = await sentiment_analyzer.analyze([text])
            r = results[0]
            return f"Sentiment: {r.label} (score={r.score:+.2f}, pos={r.positive_prob:.2f}, neg={r.negative_prob:.2f}, neutral={r.neutral_prob:.2f})"

        if not ticker:
            return "Provide either a ticker or text to analyze."

        articles = await news_aggregator.get_latest_news(ticker=ticker, limit=10)
        if not articles:
            return f"No recent news found for {ticker.upper()} to analyze sentiment."

        texts: list[str] = [f"{a.title}. {a.description or ''}" for a in articles]
        results = await sentiment_analyzer.analyze(texts)
        avg_score = sum(r.score for r in results) / len(results)
        pos = sum(1 for r in results if r.label == "positive")
        neg = sum(1 for r in results if r.label == "negative")
        neu = len(results) - pos - neg
        overall = "positive" if avg_score > 0.15 else "negative" if avg_score < -0.15 else "neutral"
        return (
            f"{ticker.upper()} news sentiment over last {len(results)} articles: overall={overall} "
            f"(avg_score={avg_score:+.3f}) — {pos} positive, {neg} negative, {neu} neutral."
        )

    return StructuredTool.from_function(
        name="analyze_sentiment",
        description=(
            "Run FinBERT financial sentiment analysis on a ticker's recent news headlines "
            "(aggregated) or on arbitrary supplied text. Returns a signed sentiment score and label."
        ),
        coroutine=_run,
        args_schema=SentimentToolInput,
    )
