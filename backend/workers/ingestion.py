"""
Ingestion Worker - Daily cron job for syncing data from Notion.
"""

import logging
import sys
from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

# Add parent directory to path for imports
sys.path.insert(0, "/app")

from app.config import get_settings
from app.models.database import SyncLog, get_session_factory
from app.services.ingestion_service import IngestionService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def run_daily_sync():
    """
    Run the daily sync job.

    Syncs pages modified in the last 24 hours.
    """
    logger.info("Starting daily sync job...")

    SessionFactory = get_session_factory()
    db = SessionFactory()

    try:
        # Sync pages modified in the last 25 hours (with buffer)
        since = datetime.utcnow() - timedelta(hours=25)

        ingestion_service = IngestionService(db=db)
        sync_log = ingestion_service.sync_from_notion(since=since)

        logger.info(
            f"Daily sync completed: "
            f"{sync_log.pages_processed} pages, "
            f"{sync_log.chunks_created} chunks, "
            f"status: {sync_log.status}"
        )

    except Exception as e:
        logger.error(f"Daily sync failed: {e}")

    finally:
        db.close()


def run_full_sync():
    """
    Run a full sync job.

    Syncs all pages from Notion database.
    """
    logger.info("Starting full sync job...")

    SessionFactory = get_session_factory()
    db = SessionFactory()

    try:
        ingestion_service = IngestionService(db=db)
        sync_log = ingestion_service.sync_from_notion(since=None)

        logger.info(
            f"Full sync completed: "
            f"{sync_log.pages_processed} pages, "
            f"{sync_log.chunks_created} chunks, "
            f"status: {sync_log.status}"
        )

    except Exception as e:
        logger.error(f"Full sync failed: {e}")

    finally:
        db.close()


def main():
    """
    Main entry point for the ingestion worker.

    Sets up scheduled jobs and runs the scheduler.
    """
    settings = get_settings()

    logger.info("Starting Ingestion Worker...")
    logger.info(f"Environment: {settings.environment}")

    # Run initial sync on startup
    logger.info("Running initial sync...")
    run_daily_sync()

    # Create scheduler
    scheduler = BlockingScheduler()

    # Daily sync at 2 AM
    scheduler.add_job(
        run_daily_sync,
        trigger=CronTrigger(hour=2, minute=0),
        id="daily_sync",
        name="Daily Notion Sync",
        replace_existing=True,
    )

    # Weekly full sync on Sunday at 3 AM
    scheduler.add_job(
        run_full_sync,
        trigger=CronTrigger(day_of_week="sun", hour=3, minute=0),
        id="weekly_full_sync",
        name="Weekly Full Sync",
        replace_existing=True,
    )

    logger.info("Scheduler configured:")
    logger.info("  - Daily sync: 2:00 AM")
    logger.info("  - Weekly full sync: Sunday 3:00 AM")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Ingestion Worker stopped.")


if __name__ == "__main__":
    main()
