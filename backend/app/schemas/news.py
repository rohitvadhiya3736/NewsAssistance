"""Pydantic schemas for normalized news articles."""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class NewsProvider(str, Enum):
    NEWSAPI = "newsapi"
    GNEWS = "gnews"
    FINNHUB = "finnhub"
    MARKETAUX = "marketaux"
    FMP = "fmp"


class SentimentLabel(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class NormalizedArticle(BaseModel):
    """Common shape every provider client must normalize its raw response into."""

    model_config = ConfigDict(use_enum_values=True)

    title: str
    description: str | None = None
    content: str | None = None
    url: str
    image_url: str | None = None
    source_name: str
    provider: NewsProvider
    published_at: datetime
    tickers: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)


class ArticleOut(NormalizedArticle):
    id: int
    sentiment_label: SentimentLabel | None = None
    sentiment_score: float | None = Field(default=None, ge=-1.0, le=1.0)

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class NewsSearchParams(BaseModel):
    query: str | None = Field(default=None, description="Free-text search query")
    ticker: str | None = Field(default=None, description="Filter by ticker symbol")
    limit: int = Field(default=20, ge=1, le=100)
    since: datetime | None = None


class NewsListResponse(BaseModel):
    count: int
    articles: list[ArticleOut]
