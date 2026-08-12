from datetime import datetime, timezone

from app.schemas.news import NewsProvider, NormalizedArticle
from app.services.news.deduplication import deduplicate_articles


def _article(title, url, provider=NewsProvider.NEWSAPI, content=""):
    return NormalizedArticle(
        title=title,
        description=None,
        content=content,
        url=url,
        source_name="Test Source",
        provider=provider,
        published_at=datetime.now(timezone.utc),
        tickers=[],
        companies=[],
    )


def test_exact_duplicate_across_providers_is_collapsed():
    articles = [
        _article("Apple beats Q3 earnings estimates", "https://cnbc.com/a", NewsProvider.NEWSAPI),
        _article("Apple beats Q3 earnings estimates", "https://cnbc.com/a?utm=x", NewsProvider.GNEWS),
    ]
    result = deduplicate_articles(articles)
    assert len(result) == 1


def test_near_duplicate_headline_is_collapsed():
    articles = [
        _article("Apple stock surges after strong Q3 earnings report", "https://reuters.com/1", NewsProvider.NEWSAPI),
        _article("Apple stock surges after strong Q3 earnings", "https://bloomberg.com/2", NewsProvider.MARKETAUX),
    ]
    result = deduplicate_articles(articles)
    assert len(result) == 1


def test_distinct_articles_are_kept():
    articles = [
        _article("Apple beats Q3 earnings estimates", "https://cnbc.com/a", NewsProvider.NEWSAPI),
        _article("Tesla recalls 100000 vehicles over battery issue", "https://reuters.com/b", NewsProvider.FINNHUB),
    ]
    result = deduplicate_articles(articles)
    assert len(result) == 2


def test_richer_content_wins_on_duplicate():
    articles = [
        _article("Apple beats Q3 earnings estimates", "https://cnbc.com/a", NewsProvider.NEWSAPI, content="short"),
        _article(
            "Apple beats Q3 earnings estimates",
            "https://cnbc.com/a",
            NewsProvider.GNEWS,
            content="a much longer and more detailed article body here",
        ),
    ]
    result = deduplicate_articles(articles)
    assert len(result) == 1
    assert "longer" in result[0].content
