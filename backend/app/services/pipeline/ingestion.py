"""
Core ingestion pipeline, invoked every `INGESTION_INTERVAL_MINUTES` by the
APScheduler job (see `scheduler.py`) and also runnable ad hoc.

Per run, for each tracked ticker:
  1. Pull latest news from all 5 providers (deduplicated by the aggregator).
  2. Link ticker/company tags (NER) onto each article.
  3. Run FinBERT sentiment on title+description.
  4. Upsert articles into Postgres (dedup on `dedup_hash`, so re-runs are
     idempotent — already-seen stories are skipped by the DB constraint).
  5. Embed newly-inserted articles into ChromaDB (`source_type="news"`).
  6. Roll up an aggregated `TickerSentimentSnapshot` for the run window.
  7. Pull + upsert the latest quote and refresh recent daily OHLCV bars.

Also does one "general market" news pull (no ticker filter) to keep a feed
of broad market headlines.
"""
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.core.database import db_session_context
from app.core.logging import get_logger
from app.repositories.news_repository import NewsRepository
from app.repositories.sentiment_repository import SentimentRepository
from app.repositories.stock_repository import StockRepository
from app.services.ai.embeddings import EmbeddingService
from app.services.ai.ner import TickerExtractor
from app.services.ai.sentiment import SentimentAnalyzer
from app.services.ai.vector_store import VectorStoreService
from app.services.news.aggregator import NewsAggregator
from app.services.pipeline.linking import NewsTickerLinker
from app.services.stocks.aggregator import StockAggregator
from app.utils.text import compute_dedup_hash

logger = get_logger(__name__)
settings = get_settings()


class IngestionPipeline:
    def __init__(
        self,
        news_aggregator: NewsAggregator | None = None,
        stock_aggregator: StockAggregator | None = None,
        sentiment_analyzer: SentimentAnalyzer | None = None,
        ticker_extractor: TickerExtractor | None = None,
        vector_store: VectorStoreService | None = None,
    ):
        self.news_aggregator = news_aggregator or NewsAggregator()
        self.stock_aggregator = stock_aggregator or StockAggregator()
        self.sentiment_analyzer = sentiment_analyzer or SentimentAnalyzer()
        self.linker = NewsTickerLinker(ticker_extractor or TickerExtractor())
        self.vector_store = vector_store or VectorStoreService(EmbeddingService())

    async def _ingest_news_for(self, ticker: str | None) -> int:
        articles = await self.news_aggregator.get_latest_news(ticker=ticker, limit=25)
        if not articles:
            return 0

        linked = self.linker.link_batch(articles, hint_ticker=ticker)
        analyzed_texts = [f"{a.title}. {a.description or ''}" for a in linked]
        sentiments = await self.sentiment_analyzer.analyze(analyzed_texts)

        rows = []
        for article, sentiment in zip(linked, sentiments, strict=True):
            rows.append(
                {
                    "title": article.title,
                    "description": article.description,
                    "content": article.content,
                    "url": article.url,
                    "image_url": article.image_url,
                    "source_name": article.source_name,
                    "provider": article.provider,
                    "published_at": article.published_at,
                    "tickers": article.tickers,
                    "companies": article.companies,
                    "sentiment_label": sentiment.label,
                    "sentiment_score": sentiment.score,
                    "dedup_hash": compute_dedup_hash(article.title, article.url),
                }
            )

        async with db_session_context() as session:
            repo = NewsRepository(session)
            inserted = await repo.bulk_upsert(rows)
        return inserted

    async def _embed_pending_articles(self) -> int:
        async with db_session_context() as session:
            repo = NewsRepository(session)
            pending = await repo.get_unembedded(limit=200)
            if not pending:
                return 0

            texts = [f"{a.title}. {a.description or ''}" for a in pending]
            metadatas = [
                {
                    "source_type": "news",
                    "source": a.source_name,
                    "url": a.url,
                    "ticker": (a.tickers[0] if a.tickers else ""),
                    "published_at": a.published_at.isoformat(),
                }
                for a in pending
            ]
            ids = [f"news-{a.id}" for a in pending]
            await self.vector_store.add_texts(texts, metadatas, ids=ids)
            await repo.mark_embedded([a.id for a in pending])
            return len(pending)

    async def _refresh_quote_and_ohlcv(self, ticker: str) -> None:
        quote = await self.stock_aggregator.get_quote(ticker)
        series = await self.stock_aggregator.get_ohlcv(ticker, outputsize=30)

        async with db_session_context() as session:
            stock_repo = StockRepository(session)
            if quote is not None:
                await stock_repo.save_quote(quote.model_dump(exclude={"ticker"}) | {"ticker": ticker.upper()})
            if series is not None and series.bars:
                bars = [
                    {
                        "ticker": ticker.upper(),
                        "trade_date": bar.trade_date,
                        "open": bar.open,
                        "high": bar.high,
                        "low": bar.low,
                        "close": bar.close,
                        "volume": bar.volume,
                        "provider": series.provider,
                    }
                    for bar in series.bars
                ]
                await stock_repo.bulk_upsert_ohlcv(bars)

    async def _rollup_sentiment(self, ticker: str, window_minutes: int) -> None:
        async with db_session_context() as session:
            news_repo = NewsRepository(session)
            since = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
            articles = await news_repo.search(ticker=ticker, since=since, limit=200)
            scored = [a for a in articles if a.sentiment_score is not None]
            if not scored:
                return

            avg_score = sum(a.sentiment_score for a in scored) / len(scored)
            positive = sum(1 for a in scored if a.sentiment_label == "positive")
            negative = sum(1 for a in scored if a.sentiment_label == "negative")
            neutral = len(scored) - positive - negative

            sentiment_repo = SentimentRepository(session)
            await sentiment_repo.save_snapshot(
                ticker=ticker.upper(),
                window_start=since,
                window_end=datetime.now(timezone.utc),
                avg_sentiment_score=avg_score,
                positive_count=positive,
                negative_count=negative,
                neutral_count=neutral,
                article_count=len(scored),
            )

    async def run_once(self) -> dict:
        started_at = datetime.now(timezone.utc)
        tracked = settings.tracked_ticker_list
        logger.info("Ingestion run starting for %d tickers", len(tracked))

        total_inserted = 0
        general_inserted = await self._ingest_news_for(None)
        total_inserted += general_inserted

        for ticker in tracked:
            try:
                inserted = await self._ingest_news_for(ticker)
                total_inserted += inserted
                await self._refresh_quote_and_ohlcv(ticker)
                await self._rollup_sentiment(ticker, settings.ingestion_interval_minutes)
            except Exception:  # noqa: BLE001
                logger.exception("Ingestion failed for ticker %s", ticker)

        embedded_count = await self._embed_pending_articles()

        duration = (datetime.now(timezone.utc) - started_at).total_seconds()
        summary = {
            "started_at": started_at.isoformat(),
            "duration_seconds": round(duration, 2),
            "tickers_processed": len(tracked),
            "articles_inserted": total_inserted,
            "articles_embedded": embedded_count,
        }
        logger.info("Ingestion run complete: %s", summary)
        return summary
