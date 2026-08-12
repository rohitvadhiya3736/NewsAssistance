"""Deduplicate news articles pulled from multiple providers.

Two articles are considered duplicates if their normalized title + source
domain hash matches (the same wire story often gets syndicated verbatim),
or if title similarity exceeds a threshold via a cheap token-overlap check
(catches near-duplicate headlines with minor rewording across providers).
"""

from app.schemas.news import NormalizedArticle
from app.utils.text import compute_dedup_hash, normalize_title

TOKEN_OVERLAP_THRESHOLD = 0.85


def _token_set(title: str) -> set:
    return set(normalize_title(title).split())


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    intersection = len(a & b)
    union = len(a | b)
    return intersection / union if union else 0.0


def deduplicate_articles(articles: list[NormalizedArticle]) -> list[NormalizedArticle]:
    """Return a deduplicated list, preferring the article with richer content
    when duplicates are found (more `content` text wins)."""
    seen_hashes: dict[str, NormalizedArticle] = {}
    kept: list[NormalizedArticle] = []
    kept_tokens: list[set] = []

    # First pass: exact hash-based dedup.
    exact_deduped: list[NormalizedArticle] = []
    for article in articles:
        h = compute_dedup_hash(article.title, article.url)
        existing = seen_hashes.get(h)
        if existing is None:
            seen_hashes[h] = article
            exact_deduped.append(article)
        else:
            richer = article if len(article.content or "") > len(existing.content or "") else existing
            seen_hashes[h] = richer
            # Replace in exact_deduped list.
            idx = exact_deduped.index(existing) if existing in exact_deduped else None
            if idx is not None:
                exact_deduped[idx] = richer

    # Second pass: fuzzy near-duplicate dedup via token overlap.
    for article in exact_deduped:
        tokens = _token_set(article.title)
        is_dup = False
        for i, existing_tokens in enumerate(kept_tokens):
            if _jaccard(tokens, existing_tokens) >= TOKEN_OVERLAP_THRESHOLD:
                is_dup = True
                if len(article.content or "") > len(kept[i].content or ""):
                    kept[i] = article
                break
        if not is_dup:
            kept.append(article)
            kept_tokens.append(tokens)

    return kept


def compute_hash_for_article(article: NormalizedArticle) -> str:
    return compute_dedup_hash(article.title, article.url)
