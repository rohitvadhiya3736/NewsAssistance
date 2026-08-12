"""Text normalization helpers used by dedup and NER."""
import hashlib
import re
from urllib.parse import urlparse

_WHITESPACE_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]")


def normalize_title(title: str) -> str:
    title = title.lower().strip()
    title = _NON_ALNUM_RE.sub("", title)
    title = _WHITESPACE_RE.sub(" ", title)
    return title.strip()


def url_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().replace("www.", "")
    except Exception:  # noqa: BLE001
        return ""


def compute_dedup_hash(title: str, url: str) -> str:
    """Hash of normalized title + source domain — catches the same story
    republished with slightly different URLs/query params across providers."""
    normalized = f"{normalize_title(title)}|{url_domain(url)}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
