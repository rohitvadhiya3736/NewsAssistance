from app.utils.text import compute_dedup_hash, normalize_title, url_domain


def test_normalize_title_strips_punctuation_and_case():
    assert normalize_title("Apple's Q3 Earnings: Beat Estimates!") == "apples q3 earnings beat estimates"


def test_normalize_title_collapses_whitespace():
    assert normalize_title("Tesla   stock   surges") == "tesla stock surges"


def test_url_domain_strips_www():
    assert url_domain("https://www.reuters.com/markets/aapl") == "reuters.com"


def test_url_domain_handles_bad_url():
    assert url_domain("not a url") == ""


def test_compute_dedup_hash_stable_for_same_title_and_domain():
    h1 = compute_dedup_hash("Apple beats Q3 estimates", "https://www.cnbc.com/story/1")
    h2 = compute_dedup_hash("Apple beats Q3 estimates", "https://cnbc.com/story/2?utm=abc")
    assert h1 == h2


def test_compute_dedup_hash_differs_for_different_titles():
    h1 = compute_dedup_hash("Apple beats Q3 estimates", "https://cnbc.com/a")
    h2 = compute_dedup_hash("Tesla misses Q3 estimates", "https://cnbc.com/a")
    assert h1 != h2
