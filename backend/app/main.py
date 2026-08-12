"""
FastAPI application entry point.

Assembles: CORS, structured logging, exception handlers, the v1 API router,
and the APScheduler-driven ingestion pipeline — all wired through an async
lifespan context so startup/shutdown is orderly (DB engine, Redis pool,
scheduler).
"""
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import dispose_engine, init_models
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.redis_client import close_redis
from app.services.pipeline.scheduler import shutdown_scheduler, start_scheduler

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)

    if not settings.is_production:
        # Convenience for local/dev; production deployments should manage
        # schema via Alembic migrations (`alembic upgrade head`) instead.
        try:
            await init_models()
            logger.info("Database tables ensured (dev mode)")
        except Exception:  # noqa: BLE001
            logger.exception("Could not initialize database tables on startup")

    if settings.enable_scheduler:
        start_scheduler()
    else:
        logger.info("In-process scheduler disabled (ENABLE_SCHEDULER=false) — expecting a dedicated worker")
    yield

    logger.info("Shutting down %s", settings.app_name)
    if settings.enable_scheduler:
        shutdown_scheduler()
    await close_redis()
    await dispose_engine()


app = FastAPI(
    title=settings.app_name,
    description=(
        "Financial AI Assistant — multi-source news + stock data aggregation, "
        "FinBERT sentiment, RAG over filings, a LangChain tool-using agent, and "
        "an ML price-direction predictor. Predictions are probabilistic and are "
        "not financial advice."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    # In dev, `next dev` silently picks 3001/3002/... whenever 3000 is
    # already taken, which used to hard-break every dashboard fetch with a
    # CORS block until someone noticed and manually added the new port to
    # BACKEND_CORS_ORIGINS. Allow any localhost port here instead so that
    # class of bug can't recur; production still uses the explicit
    # allow_origins list above (this regex is None there).
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1):\d+$" if not settings.is_production else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %d (%.1fms)", request.method, request.url.path, response.status_code, duration_ms
    )
    return response


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["root"])
async def root() -> dict:
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "api_prefix": settings.api_v1_prefix,
        "disclaimer": "Predictions and AI-generated content are for research/educational purposes only and are not financial advice.",
    }
