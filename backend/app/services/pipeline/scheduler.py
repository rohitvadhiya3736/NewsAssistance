"""
APScheduler wiring: runs `IngestionPipeline.run_once()` every
`INGESTION_INTERVAL_MINUTES` (default 5). Started/stopped from the FastAPI
app's lifespan context so it shares the process and event loop.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.pipeline.ingestion import IngestionPipeline

logger = get_logger(__name__)
settings = get_settings()

_scheduler: AsyncIOScheduler | None = None


async def _run_ingestion_job() -> None:
    pipeline = IngestionPipeline()
    try:
        await pipeline.run_once()
    except Exception:  # noqa: BLE001
        logger.exception("Scheduled ingestion run raised an unhandled exception")


def start_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    _scheduler = AsyncIOScheduler(timezone="UTC")
    _scheduler.add_job(
        _run_ingestion_job,
        trigger=IntervalTrigger(minutes=settings.ingestion_interval_minutes),
        id="news_stock_ingestion",
        next_run_time=None,  # first run scheduled below, avoids a slow blocking startup
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("Ingestion scheduler started (every %d minutes)", settings.ingestion_interval_minutes)
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Ingestion scheduler stopped")


async def trigger_ingestion_now() -> dict:
    """Manually trigger an ingestion run (e.g. from an admin endpoint or test)."""
    pipeline = IngestionPipeline()
    return await pipeline.run_once()
