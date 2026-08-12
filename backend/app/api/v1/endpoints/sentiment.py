"""Sentiment analysis endpoints: ad hoc text analysis + persisted ticker summaries."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_sentiment_analyzer
from app.core.exceptions import NotFoundError
from app.repositories.sentiment_repository import SentimentRepository
from app.schemas.news import SentimentLabel
from app.schemas.sentiment import SentimentAnalyzeRequest, SentimentAnalyzeResponse, TickerSentimentSummary
from app.services.ai.sentiment import SentimentAnalyzer

router = APIRouter(prefix="/sentiment", tags=["sentiment"])


@router.post("/analyze", response_model=SentimentAnalyzeResponse)
async def analyze_sentiment(
    payload: SentimentAnalyzeRequest, analyzer: SentimentAnalyzer = Depends(get_sentiment_analyzer)
) -> SentimentAnalyzeResponse:
    results = await analyzer.analyze(payload.texts)
    return SentimentAnalyzeResponse(results=results)


@router.get("/{ticker}", response_model=TickerSentimentSummary)
async def get_ticker_sentiment(ticker: str, db: AsyncSession = Depends(get_db)) -> TickerSentimentSummary:
    repo = SentimentRepository(db)
    snapshot = await repo.latest_for_ticker(ticker)
    if snapshot is None:
        raise NotFoundError(
            f"No sentiment snapshot yet for {ticker.upper()} — the ingestion pipeline runs every "
            "few minutes and needs at least one pass with news for this ticker."
        )

    label = (
        SentimentLabel.POSITIVE
        if snapshot.avg_sentiment_score > 0.15
        else SentimentLabel.NEGATIVE
        if snapshot.avg_sentiment_score < -0.15
        else SentimentLabel.NEUTRAL
    )
    return TickerSentimentSummary(
        ticker=snapshot.ticker,
        window_start=snapshot.window_start,
        window_end=snapshot.window_end,
        avg_sentiment_score=snapshot.avg_sentiment_score,
        positive_count=snapshot.positive_count,
        negative_count=snapshot.negative_count,
        neutral_count=snapshot.neutral_count,
        article_count=snapshot.article_count,
        label=label,
    )
