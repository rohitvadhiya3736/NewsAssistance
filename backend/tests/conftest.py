"""Shared pytest fixtures.

Tests avoid requiring a live Postgres/Redis/ChromaDB/GPU by exercising pure
business logic directly (feature engineering, dedup, NER gazetteer,
heuristic fallbacks) and by testing the FastAPI app's DB-independent routes
through `TestClient`. Full integration tests against real infra belong in
`tests/integration` and are marked so they can be skipped in constrained CI
environments.
"""
import os
import sys
from pathlib import Path

import pytest

# Ensure `app` package resolves when tests run from the repo root or backend/.
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")
os.environ.setdefault("ENVIRONMENT", "test")


@pytest.fixture
def sample_ohlcv_df():
    import numpy as np
    import pandas as pd

    dates = pd.date_range("2024-01-01", periods=260, freq="B")
    rng = np.random.default_rng(42)
    close = 100 + np.cumsum(rng.normal(0, 1.2, size=len(dates)))
    close = np.maximum(close, 1.0)
    high = close + rng.uniform(0.1, 1.5, size=len(dates))
    low = close - rng.uniform(0.1, 1.5, size=len(dates))
    open_ = close + rng.normal(0, 0.5, size=len(dates))
    volume = rng.integers(1_000_000, 5_000_000, size=len(dates))

    df = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=dates
    )
    return df
