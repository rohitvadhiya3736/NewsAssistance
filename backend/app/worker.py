"""
Standalone ingestion-worker entrypoint.

Runs the same APScheduler-driven `IngestionPipeline` as the API process's
in-process scheduler, but as its own long-lived process — this is what the
`scheduler` service in docker-compose runs (`python -m app.worker`), while
the `backend` (API) service runs with `ENABLE_SCHEDULER=false`. Splitting
these means the request-serving process and the periodic
news/stock/embedding pipeline can be restarted, resourced, and scaled
independently.

Usage:
    python -m app.worker
"""
import asyncio
import signal

from app.core.config import get_settings
from app.core.database import dispose_engine, init_models
from app.core.logging import configure_logging, get_logger
from app.core.redis_client import close_redis
from app.services.pipeline.scheduler import shutdown_scheduler, start_scheduler, trigger_ingestion_now

configure_logging()
logger = get_logger(__name__)
settings = get_settings()


async def main() -> None:
    logger.info("Starting ingestion worker (interval=%dm)", settings.ingestion_interval_minutes)

    if not settings.is_production:
        try:
            await init_models()
        except Exception:  # noqa: BLE001
            logger.exception("Could not initialize database tables on worker startup")

    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    start_scheduler()

    # Run one pass immediately on startup so data is populated right away
    # rather than waiting for the first interval to elapse.
    try:
        await trigger_ingestion_now()
    except Exception:  # noqa: BLE001
        logger.exception("Initial ingestion run failed")

    await stop_event.wait()

    logger.info("Stopping ingestion worker")
    shutdown_scheduler()
    await close_redis()
    await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
