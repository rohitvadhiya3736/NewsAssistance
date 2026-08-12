"""
Integration-style tests that exercise the FastAPI app through its ASGI
interface without requiring a live Postgres/Redis/ChromaDB — `TestClient`
only triggers the lifespan (which touches the DB) when used as a context
manager, so plain `.get()` calls here hit routes that don't need a DB
session, verifying the app assembles and routes correctly end to end.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint_returns_app_metadata():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["name"]
    assert "disclaimer" in body


def test_health_endpoint_ok():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_openapi_schema_includes_all_routers():
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    expected_prefixes = ["/news", "/stocks", "/sentiment", "/predictions", "/chat", "/documents"]
    for prefix in expected_prefixes:
        assert any(p.startswith(f"/api/v1{prefix}") for p in paths), f"missing routes for {prefix}"


def test_sentiment_analyze_endpoint_with_heuristic_fallback(monkeypatch):
    """Exercises the POST /sentiment/analyze route end-to-end, forcing the
    lexicon heuristic so no model download is required in CI."""
    from app.core.dependencies import get_sentiment_analyzer

    def _force_heuristic():
        from app.services.ai.sentiment import SentimentAnalyzer

        analyzer = SentimentAnalyzer()
        analyzer._load_failed = True
        return analyzer

    app.dependency_overrides[get_sentiment_analyzer] = _force_heuristic
    try:
        response = client.post("/api/v1/sentiment/analyze", json={"texts": ["record profit growth"]})
        assert response.status_code == 200
        results = response.json()["results"]
        assert results[0]["label"] == "positive"
    finally:
        app.dependency_overrides.pop(get_sentiment_analyzer, None)
