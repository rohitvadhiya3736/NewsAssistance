"""News article ORM model — normalized, deduplicated storage for all 5 providers."""
from datetime import datetime, timezone

from sqlalchemy import ARRAY, DateTime, Float, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class NewsArticle(Base):
    __tablename__ = "news_articles"
    __table_args__ = (
        Index("ix_news_articles_dedup_hash", "dedup_hash", unique=True),
        Index("ix_news_articles_published_at", "published_at"),
        Index("ix_news_articles_tickers", "tickers", postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Content
    title: Mapped[str] = mapped_column(String(1024))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(2048))
    image_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    # Source
    source_name: Mapped[str] = mapped_column(String(256))
    provider: Mapped[str] = mapped_column(String(64))  # newsapi|gnews|finnhub|marketaux|fmp
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # Enrichment (populated by the AI pipeline)
    tickers: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    companies: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    sentiment_label: Mapped[str | None] = mapped_column(String(16), nullable=True)  # positive|negative|neutral
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # -1..1
    embedded: Mapped[bool] = mapped_column(default=False)

    # Dedup: sha256(normalized_title + normalized_url_or_domain)
    dedup_hash: Mapped[str] = mapped_column(String(64))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<NewsArticle id={self.id} provider={self.provider} title={self.title[:40]!r}>"
