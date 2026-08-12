# Financial AI Assistant

A production-grade financial intelligence platform combining real-time market data,
multi-source news aggregation, FinBERT sentiment analysis, retrieval-augmented
generation (RAG) over SEC filings/earnings reports, a LangChain tool-using agent,
and a LightGBM next-day direction predictor — served through an async FastAPI
backend and a Next.js dashboard.

> **Not financial advice.** All predictions are probabilistic model outputs for
> research/educational purposes and are clearly labeled as such throughout the
> product. Nothing here should be construed as investment advice.

---

## 1. Architecture

```
                                   ┌─────────────────────────┐
                                   │        Next.js UI       │
                                   │  Dashboard / Chat / PDF │
                                   └────────────┬─────────────┘
                                                │ REST / WS
                                   ┌────────────▼─────────────┐
                                   │        FastAPI App        │
                                   │  routers → services → repo│
                                   └───┬───────┬───────┬──────┘
                    ┌──────────────────┘       │       └───────────────────┐
                    ▼                          ▼                           ▼
        ┌───────────────────┐      ┌───────────────────┐       ┌────────────────────┐
        │  Data Aggregators   │      │   AI / RAG Layer   │       │   ML Prediction     │
        │  5x News APIs       │      │  FinBERT sentiment │       │  LightGBM direction │
        │  5x Stock APIs      │      │  NER ticker linking│       │  + confidence score  │
        └─────────┬──────────┘      │  Embeddings→Chroma │       └──────────┬──────────┘
                  │                  │  LangChain Agent    │                  │
                  ▼                  └─────────┬───────────┘                  │
        ┌───────────────────┐                  │                              │
        │  Ingestion Pipeline │◄─────────────────┘                              │
        │  (APScheduler, 5m)  │                                                 │
        └─────────┬──────────┘                                                 │
                  ▼                                                            ▼
        ┌───────────────────┐        ┌───────────────────┐        ┌────────────────────┐
        │   PostgreSQL        │        │   Redis Cache      │        │   ChromaDB (vectors) │
        └───────────────────┘        └───────────────────┘        └────────────────────┘
```

See [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md)
for service-level detail.

## 2. Repository layout

```
.
├── backend/                  FastAPI app, AI/ML pipelines, tests
│   ├── app/
│   │   ├── core/              config, logging, db, redis, DI, exceptions
│   │   ├── models/             SQLAlchemy ORM models
│   │   ├── schemas/            Pydantic request/response models
│   │   ├── api/v1/endpoints/   REST routers
│   │   ├── services/
│   │   │   ├── news/            5 news provider clients + aggregator + dedup
│   │   │   ├── stocks/          5 stock provider clients + aggregator
│   │   │   ├── ai/              sentiment, NER, embeddings, RAG, agent, tools
│   │   │   ├── ml/              feature engineering + LightGBM train/predict
│   │   │   └── pipeline/        ingestion, scheduler, news↔ticker linking
│   │   └── repositories/       DB access layer (dependency-injected)
│   ├── tests/                 unit + integration tests
│   ├── alembic/                DB migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 Next.js 14 (App Router) + TypeScript + Tailwind
│   ├── app/                    pages: dashboard, chat, upload
│   ├── components/             chart, news feed, sentiment gauge, prediction card...
│   └── Dockerfile
├── docker-compose.yml         postgres, redis, chromadb, backend, scheduler, frontend
├── .github/workflows/ci.yml   lint + test on push/PR
└── .env.example
```

## 3. Quick start

```bash
# 1. Copy the env template and fill in API keys (see section 4)
cp .env.example .env

# 2. Build and start everything: postgres, redis, chromadb, backend, scheduler, frontend
docker compose up --build
```

> If you're on zsh (macOS default) and copy-paste commands from this README,
> paste one line at a time or drop trailing `# comments` — zsh's interactive
> mode doesn't treat `#` as a comment by default, so `docker compose up --build  # ...`
> pasted as one line gets parsed as `docker compose up --build # ...` with
> `#` and everything after it treated as literal service-name arguments,
> producing `no such service: #`.

- Backend docs: http://localhost:8000/docs
- Frontend: http://localhost:3000

### Local (non-Docker) backend dev

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Local frontend dev

```bash
cd frontend
npm install
npm run dev
```

## 4. Environment variables

All secrets are read from environment variables — nothing is hardcoded. Copy
`.env.example` to `.env` and fill in the keys you have. Any integration whose
key is missing degrades gracefully: the aggregator skips that provider and
logs a warning instead of failing the request.

**Every provider below has a genuine free tier — nothing in this project
requires a paid plan.** Yahoo Finance needs no key at all and is tried
first, so the app is usable with zero signups; add the others as you like
for broader coverage and fallback.

| Variable | Purpose | Free tier | Sign up |
|---|---|---|---|
| `NEWSAPI_KEY` | NewsAPI.org | 100 req/day (dev use) | [newsapi.org/register](https://newsapi.org/register) |
| `GNEWS_KEY` | GNews.io | 100 req/day | [gnews.io/register](https://gnews.io/register) |
| `FINNHUB_KEY` | Finnhub (news + quotes + fundamentals) | 60 req/min | [finnhub.io/register](https://finnhub.io/register) |
| `MARKETAUX_KEY` | MarketAux news | 100 req/day | [marketaux.com](https://www.marketaux.com/account/dashboard) |
| `FMP_KEY` | Financial Modeling Prep (news + fundamentals) | 250 req/day | [financialmodelingprep.com/register](https://site.financialmodelingprep.com/register) |
| `ALPHAVANTAGE_KEY` | Alpha Vantage | 25 req/day, 5 req/min | [alphavantage.co](https://www.alphavantage.co/support/#api-key) |
| `TWELVEDATA_KEY` | Twelve Data | 800 credits/day, 8 req/min | [twelvedata.com/pricing](https://twelvedata.com/pricing) → Basic |
| `POLYGON_KEY` | Polygon.io (now under the Massive brand) | 5 req/min, EOD data | [polygon.io/pricing](https://polygon.io/pricing) → Basic |
| `LLM_PROVIDER` + `OLLAMA_*` | Local LLM for the LangChain agent + RAG | **$0 forever, no key** | [ollama.com](https://ollama.com) (see below) |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | Alternative cloud LLM providers | pay-as-you-go, no free tier | [platform.openai.com](https://platform.openai.com/) / [console.anthropic.com](https://console.anthropic.com/) |
| `DATABASE_URL` | PostgreSQL async DSN | — | self-hosted via Docker Compose |
| `REDIS_URL` | Redis connection | — | self-hosted via Docker Compose |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | — | self-hosted via Docker Compose |

**Running the whole project for $0**: set `LLM_PROVIDER=ollama` (the
`.env.example` default). Install [Ollama](https://ollama.com) on your Mac,
run `ollama pull llama3.1:8b` once, and keep the Ollama app running — the
agent and RAG synthesis then run against that local model instead of a paid
API, with no key, no billing, and no rate limits. `OPENAI_API_KEY` /
`ANTHROPIC_API_KEY` are only needed if you set `LLM_PROVIDER` to `openai` or
`anthropic` instead. Either way, if no LLM is configured/reachable, the RAG
and chat endpoints fall back to returning retrieved context / direct tool
lookups instead of an LLM-composed answer (see `RAGService`/`FinancialAgent`
degraded modes) — the rest of the app (news, quotes, indicators, sentiment,
predictions) works fully without any LLM at all.

Yahoo Finance (`yfinance`) requires no API key.

## 5. Key design decisions

- **Provider abstraction**: every news/stock provider implements a common
  `BaseNewsClient` / `BaseStockClient` interface and returns a normalized
  Pydantic model. The `NewsAggregator` / `StockAggregator` fan out requests
  concurrently (`asyncio.gather`), merge, deduplicate, and fall back across
  providers on failure or rate-limit.
- **Caching**: all outbound provider calls are wrapped with a Redis cache
  (TTL configurable per data type) to respect rate limits and cut latency.
- **Ingestion**: an APScheduler job runs every 5 minutes, pulling fresh news
  + quotes for the tracked ticker universe, running sentiment + NER + ticker
  linking, embedding new articles into ChromaDB, and persisting normalized
  rows to Postgres.
- **RAG**: LangChain `RecursiveCharacterTextSplitter` + sentence-transformer
  embeddings (`all-MiniLM-L6-v2`) index both ingested news and uploaded PDFs
  (10-K/10-Q/earnings decks) into ChromaDB, namespaced by ticker.
  Same store, one interface — the agent's RAG tool queries across both.
- **Agent**: a LangChain tool-calling agent picks from 7 tools (news,
  quotes, technical indicators, fundamentals, RAG search, sentiment,
  price prediction) and composes a cited, structured final answer.
- **ML**: LightGBM binary classifier over OHLCV-derived technical
  indicators + aggregated news sentiment + volume + index features,
  predicting next-session up/down direction with a calibrated confidence
  score. Every prediction returned to the user is labeled probabilistic,
  not investment advice.

## 6. Testing & CI

```bash
cd backend && pytest -q
```

GitHub Actions (`.github/workflows/ci.yml`) runs lint (ruff) + backend unit
tests + frontend build on every push/PR.

## 7. Disclaimer

This project is for research and educational purposes only. Nothing it
outputs — sentiment scores, RAG answers, or ML predictions — constitutes
financial advice. Markets are risky; consult a licensed financial advisor
before making investment decisions.
