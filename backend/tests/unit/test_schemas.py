from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.news import NewsProvider, NormalizedArticle
from app.schemas.prediction import Direction, PredictionResponse
from app.schemas.sentiment import SentimentResult


def test_normalized_article_requires_title_and_url():
    with pytest.raises(ValidationError):
        NormalizedArticle(
            description=None,
            source_name="x",
            provider=NewsProvider.NEWSAPI,
            published_at=datetime.now(timezone.utc),
        )


def test_normalized_article_valid_construction():
    article = NormalizedArticle(
        title="Test headline",
        url="https://example.com/a",
        source_name="Example",
        provider=NewsProvider.GNEWS,
        published_at=datetime.now(timezone.utc),
    )
    assert article.tickers == []


def test_sentiment_result_score_bounds():
    with pytest.raises(ValidationError):
        SentimentResult(label="positive", score=2.0, positive_prob=0.5, negative_prob=0.3, neutral_prob=0.2)


def test_prediction_response_includes_disclaimer():
    response = PredictionResponse(
        ticker="AAPL",
        prediction_date=datetime.now(timezone.utc).date(),
        direction=Direction.UP,
        confidence=0.7,
        probability_up=0.7,
        probability_down=0.3,
        model_version="heuristic-v1",
        generated_at=datetime.now(timezone.utc),
    )
    assert "not financial advice" in response.disclaimer.lower() or "not constitute" in response.disclaimer.lower()
