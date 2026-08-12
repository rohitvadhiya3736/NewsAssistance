"""News ↔ ticker/company linking.

Wraps `TickerExtractor` (see `app.services.ai.ner`) to attach ticker and
company-name tags to normalized articles during ingestion, and to backfill
tickers on already-stored articles that were inserted before enrichment ran
(e.g. the very first ingestion pass, or if NER config changes later).
"""

from app.core.logging import get_logger
from app.schemas.news import NormalizedArticle
from app.services.ai.ner import TickerExtractor

logger = get_logger(__name__)


class NewsTickerLinker:
    def __init__(self, extractor: TickerExtractor | None = None):
        self.extractor = extractor or TickerExtractor()

    def link_article(self, article: NormalizedArticle, hint_ticker: str | None = None) -> NormalizedArticle:
        text = f"{article.title}. {article.description or ''}"
        tickers, companies = self.extractor.extract(text)
        if hint_ticker:
            hint = hint_ticker.upper()
            if hint not in tickers:
                tickers.append(hint)
        merged_tickers = sorted(set(article.tickers) | set(tickers))
        merged_companies = sorted(set(article.companies) | set(companies))
        return article.model_copy(update={"tickers": merged_tickers, "companies": merged_companies})

    def link_batch(self, articles: list[NormalizedArticle], hint_ticker: str | None = None) -> list[NormalizedArticle]:
        return [self.link_article(a, hint_ticker=hint_ticker) for a in articles]
