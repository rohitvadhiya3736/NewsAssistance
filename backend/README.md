# Backend — Financial AI Assistant

FastAPI + SQLAlchemy (async) + LangChain + LightGBM/XGBoost.

## Layout

```
app/
├── core/            settings, logging, async DB session, Redis cache, DI, exceptions
├── models/          SQLAlchemy ORM: NewsArticle, StockQuote/OHLCV, TickerSentimentSnapshot,
│                    Document, Prediction
├── schemas/         Pydantic request/response models
├── api/v1/endpoints/  news, stocks, sentiment, predictions, chat, documents, health
├── repositories/    DB access layer, constructor-injected with an AsyncSession
├── services/
│   ├── news/          newsapi/gnews/finnhub/marketaux/fmp clients + aggregator + dedup
│   ├── stocks/         yahoo/alphavantage/finnhub/twelvedata/polygon clients + aggregator
│   ├── ai/             FinBERT sentiment, ticker/company NER, embeddings, ChromaDB store,
│   │                   LangChain RAG, PDF ingestion, and the agent + its 7 tools
│   ├── ml/              technical-indicator features, dataset builder, LightGBM/XGBoost
│   │                   train/predict, filesystem model registry
│   └── pipeline/        ingestion orchestration, news↔ticker linking, APScheduler wiring
├── worker.py         standalone entrypoint for the dedicated ingestion-scheduler container
└── main.py           FastAPI app assembly (CORS, logging, exception handlers, lifespan)
```

## Running locally (no Docker)

Requires a local Postgres + Redis (Chroma falls back to an embedded persistent
client at `CHROMA_PERSIST_DIR` if no server is reachable at `CHROMA_HOST:CHROMA_PORT`).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# pydantic-settings reads .env from the current directory (backend/), so
# copy the template here rather than relying on the repo-root .env used by Docker:
cp ../.env.example .env

# Apply migrations, or skip this and let the app auto-create tables in dev (see main.py)
alembic upgrade head

uvicorn app.main:app --reload
```

In a second terminal, run the ingestion worker (or rely on the API process's
in-process scheduler when `ENABLE_SCHEDULER=true`, the default):

```bash
python -m app.worker
```

## Running the LLM for $0 (Ollama)

`LLM_PROVIDER=ollama` (the `.env.example` default) runs a model locally via
[Ollama](https://ollama.com) — no API key, no billing, no rate limits.

```bash
# 1. Install Ollama (macOS): https://ollama.com/download, or `brew install ollama`
# 2. Pull a tool-calling-capable model once (~5GB download):
ollama pull llama3.1:8b

# 3. Leave the Ollama app/daemon running in the background (it listens on
#    localhost:11434 by default), then just start the backend as usual.
```

If your machine is memory-constrained, `llama3.2:3b` is a smaller/faster
alternative — set `OLLAMA_MODEL=llama3.2:3b` in `.env`. Any model you use
with the agent must support tool calling (Llama 3.1/3.2, Qwen2.5, Mistral
Nemo, and command-r all do); plain non-tool-calling models will make the
agent fall back to degraded mode.

In Docker, the `backend` service reaches Ollama on the host Mac via
`http://host.docker.internal:11434` (already wired in `docker-compose.yml`)
— you don't need to run Ollama inside a container.

To use a paid cloud provider instead, set `LLM_PROVIDER=openai` or
`anthropic` and the matching `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`.

## Training the ML prediction model

The `/predictions/{ticker}` endpoint works out of the box via a transparent
heuristic fallback (RSI + MACD + sentiment momentum) even with no trained
model. To train a real LightGBM/XGBoost model once you have some OHLCV
history ingested:

```bash
python -m app.services.ml.train --ticker AAPL

# Pooled fallback model trained across all TRACKED_TICKERS:
python -m app.services.ml.train --global-model
```

Models are saved under `MODEL_STORE_DIR` (`./models_store` by default) with a
JSON metadata sidecar (feature list, metrics, version). `PredictionService`
tries the per-ticker model first, then the pooled `GLOBAL` model, then the
heuristic.

## Tests

```bash
pytest -q
pytest --cov=app --cov-report=term-missing
ruff check .
```

`pytest -q` runs unit + integration tests; none require a live DB/Redis.

Unit tests exercise pure logic (technical indicators, dedup, NER gazetteer,
sentiment heuristic fallback, schema validation) without external services.
Integration tests hit the FastAPI app via `TestClient` on routes that don't
require a live database.

## Notable design choices

- **Every external provider call degrades gracefully.** Missing API key →
  skipped with a log line. Upstream failure/rate-limit → caught, logged,
  next provider tried (stocks) or simply excluded from the merge (news).
  The system stays functional with zero paid API keys configured (Yahoo
  Finance needs none).
- **Redis caching** wraps every provider call (`RedisCache`, per-provider
  namespace) with configurable TTLs, and itself degrades gracefully — a
  Redis outage means "no caching," not "API down."
- **LangChain agent** uses `langchain.agents.create_agent` (the LangGraph-based
  tool-calling runtime that replaced the older `create_tool_calling_agent` +
  `AgentExecutor` pair in LangChain 1.x). `LLM_PROVIDER` selects `openai`,
  `anthropic`, or `ollama` (local, $0, no key — see above) — the agent picks
  whichever is configured via a single dispatch in `_build_llm()`. If no LLM
  is configured/reachable, the agent falls back to direct single-tool
  keyword routing rather than failing.
