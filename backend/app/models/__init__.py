"""
SQLAlchemy ORM models. Import all models here so Alembic autogenerate and
`Base.metadata.create_all` can discover them.
"""
from app.models.document import Document  # noqa: F401
from app.models.news import NewsArticle  # noqa: F401
from app.models.prediction import Prediction  # noqa: F401
from app.models.sentiment import TickerSentimentSnapshot  # noqa: F401
from app.models.stock import StockOHLCV, StockQuote  # noqa: F401

__all__ = [
    "Document",
    "NewsArticle",
    "Prediction",
    "TickerSentimentSnapshot",
    "StockOHLCV",
    "StockQuote",
]
