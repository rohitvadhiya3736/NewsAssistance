"""
Dependency-injection wiring for FastAPI routes.

Centralizing dependency providers here keeps endpoint modules thin and makes
services trivially mockable in tests (override via `app.dependency_overrides`).
"""
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db  # re-exported for convenience
from app.repositories.document_repository import DocumentRepository
from app.repositories.news_repository import NewsRepository
from app.repositories.stock_repository import StockRepository
from app.services.ai.agent.agent import FinancialAgent
from app.services.ai.embeddings import EmbeddingService
from app.services.ai.ner import TickerExtractor
from app.services.ai.rag import RAGService
from app.services.ai.sentiment import SentimentAnalyzer
from app.services.ai.vector_store import VectorStoreService
from app.services.ml.predict import PredictionService
from app.services.news.aggregator import NewsAggregator
from app.services.stocks.aggregator import StockAggregator

__all__ = ["get_db"]


# --- Singletons for stateless/heavy-to-init services ------------------------
@lru_cache
def get_news_aggregator() -> NewsAggregator:
    return NewsAggregator()


@lru_cache
def get_stock_aggregator() -> StockAggregator:
    return StockAggregator()


@lru_cache
def get_sentiment_analyzer() -> SentimentAnalyzer:
    return SentimentAnalyzer()


@lru_cache
def get_ticker_extractor() -> TickerExtractor:
    return TickerExtractor()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache
def get_vector_store() -> VectorStoreService:
    return VectorStoreService(embedding_service=get_embedding_service())


@lru_cache
def get_rag_service() -> RAGService:
    return RAGService(vector_store=get_vector_store())


@lru_cache
def get_prediction_service() -> PredictionService:
    return PredictionService()


@lru_cache
def get_financial_agent() -> FinancialAgent:
    return FinancialAgent(
        news_aggregator=get_news_aggregator(),
        stock_aggregator=get_stock_aggregator(),
        rag_service=get_rag_service(),
        sentiment_analyzer=get_sentiment_analyzer(),
        prediction_service=get_prediction_service(),
    )


# --- Per-request repositories (need a DB session) ---------------------------
def get_news_repository(db: AsyncSession) -> NewsRepository:
    return NewsRepository(db)


def get_stock_repository(db: AsyncSession) -> StockRepository:
    return StockRepository(db)


def get_document_repository(db: AsyncSession) -> DocumentRepository:
    return DocumentRepository(db)
