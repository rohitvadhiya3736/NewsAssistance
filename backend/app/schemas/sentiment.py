"""Pydantic schemas for sentiment analysis results."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.news import SentimentLabel


class SentimentResult(BaseModel):
    label: SentimentLabel
    score: float = Field(ge=-1.0, le=1.0, description="Signed sentiment score, -1 (very negative) to 1 (very positive)")
    positive_prob: float = Field(ge=0.0, le=1.0)
    negative_prob: float = Field(ge=0.0, le=1.0)
    neutral_prob: float = Field(ge=0.0, le=1.0)


class TickerSentimentSummary(BaseModel):
    ticker: str
    window_start: datetime
    window_end: datetime
    avg_sentiment_score: float
    positive_count: int
    negative_count: int
    neutral_count: int
    article_count: int
    label: SentimentLabel


class SentimentAnalyzeRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=100)


class SentimentAnalyzeResponse(BaseModel):
    results: list[SentimentResult]
