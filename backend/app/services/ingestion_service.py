"""
Ingestion Service - Handles data ingestion from Notion.
Orchestrates the full pipeline: fetch -> parse -> chunk -> embed -> store.
"""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.database import SyncLog
from app.models.schemas import TranscriptionChunk, VideoCreate
from app.repositories.video_repository import VideoRepository
from app.services.notion_service import NotionService
from app.services.vector_store_service import VectorStoreService
from app.utils.chunker import TemporalChunker

logger = logging.getLogger(__name__)


class IngestionService:
    """
    Service for data ingestion from Notion.

    Follows Single Responsibility Principle - handles ingestion pipeline only.
    """

    def __init__(
        self,
        db: Session,
        notion_service: Optional[NotionService] = None,
        vector_store: Optional[VectorStoreService] = None,
    ):
        """
        Initialize IngestionService.

        Args:
            db: Database session
            notion_service: NotionService instance
            vector_store: VectorStoreService instance
        """
        self.db = db
        self.video_repo = VideoRepository(db)
        self.notion = notion_service or NotionService()
        self.vector_store = vector_store or VectorStoreService()
        self.chunker = TemporalChunker()
        self.settings = get_settings()

    def sync_from_notion(self, since: Optional[datetime] = None) -> SyncLog:
        """
        Sync data from Notion database.

        Args:
            since: Only sync pages modified after this datetime

        Returns:
            SyncLog with sync results
        """
        # Create sync log
        sync_log = SyncLog(started_at=datetime.utcnow(), status="running")
        self.db.add(sync_log)
        self.db.commit()

        errors = []
        pages_processed = 0
        chunks_created = 0

        try:
            # Fetch pages from Notion
            pages = self.notion.get_modified_pages(since=since)
            logger.info(f"Found {len(pages)} pages to process")

            for page in pages:
                try:
                    result = self._process_page(page)
                    pages_processed += 1
                    chunks_created += result["chunks_created"]

                except Exception as e:
                    error_msg = f"Error processing page {page.get('id')}: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            sync_log.status = "success" if not errors else "partial"

        except Exception as e:
            error_msg = f"Sync failed: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)
            sync_log.status = "error"

        # Update sync log
        sync_log.finished_at = datetime.utcnow()
        sync_log.pages_processed = pages_processed
        sync_log.chunks_created = chunks_created
        sync_log.errors = errors if errors else None
        self.db.commit()

        logger.info(
            f"Sync completed: {pages_processed} pages, {chunks_created} chunks, "
            f"{len(errors)} errors"
        )

        return sync_log

    def _process_page(self, page: dict) -> dict:
        """
        Process a single Notion page.

        Args:
            page: Notion page object

        Returns:
            Dictionary with processing results
        """
        page_id = page.get("id", "")

        # Parse page properties
        video_data = self.notion.parse_page_properties(page)

        # Get or create video record
        video, created = self.video_repo.get_or_create_by_notion_id(video_data)

        if not created:
            # Delete existing chunks for re-indexing
            self.vector_store.delete_video_chunks(str(video.id))

        # Fetch page content
        content = self.notion.get_page_content(page_id)

        if not content.strip():
            logger.warning(f"Empty content for page {page_id}")
            self.video_repo.mark_indexed(video.id, chunk_count=0)
            return {"chunks_created": 0}

        # Parse transcription
        segments = self.notion.parse_transcription(content)

        # Create chunks
        chunks = self.chunker.create_chunks(
            segments=segments,
            video_id=str(video.id),
            video_title=video.title,
            video_url=video.video_url,
            notion_url=video.notion_url,
            meeting_date=video.meeting_date,
            participants=video.participants or [],
            project=video.project,
            tags=video.tags or [],
        )

        # Index chunks
        chunks_created = self.vector_store.index_chunks(chunks)

        # Update video status
        self.video_repo.mark_indexed(video.id, chunk_count=chunks_created)

        logger.info(f"Processed page {page_id}: {chunks_created} chunks")

        return {"chunks_created": chunks_created}

    def reindex_video(self, video_id: UUID) -> dict:
        """
        Reindex a specific video.

        Args:
            video_id: Video ID to reindex

        Returns:
            Dictionary with reindex results
        """
        video = self.video_repo.get_by_id(video_id)
        if not video:
            raise ValueError(f"Video {video_id} not found")

        # Delete existing chunks
        self.vector_store.delete_video_chunks(str(video.id))

        # Fetch fresh content from Notion
        content = self.notion.get_page_content(video.notion_page_id)

        if not content.strip():
            self.video_repo.mark_indexed(video.id, chunk_count=0)
            return {"chunks_created": 0, "status": "empty"}

        # Parse and chunk
        segments = self.notion.parse_transcription(content)
        chunks = self.chunker.create_chunks(
            segments=segments,
            video_id=str(video.id),
            video_title=video.title,
            video_url=video.video_url,
            notion_url=video.notion_url,
            meeting_date=video.meeting_date,
            participants=video.participants or [],
            project=video.project,
            tags=video.tags or [],
        )

        # Index
        chunks_created = self.vector_store.index_chunks(chunks)
        self.video_repo.mark_indexed(video.id, chunk_count=chunks_created)

        return {"chunks_created": chunks_created, "status": "success"}

    def get_sync_status(self) -> dict:
        """
        Get the status of the last sync.

        Returns:
            Dictionary with sync status
        """
        last_sync = (
            self.db.query(SyncLog)
            .order_by(SyncLog.started_at.desc())
            .first()
        )

        if not last_sync:
            return {"status": "never_synced", "last_sync": None}

        return {
            "status": last_sync.status,
            "last_sync": last_sync.started_at.isoformat(),
            "finished_at": last_sync.finished_at.isoformat() if last_sync.finished_at else None,
            "pages_processed": last_sync.pages_processed,
            "chunks_created": last_sync.chunks_created,
            "errors": last_sync.errors,
        }

    def get_stats(self) -> dict:
        """
        Get ingestion statistics.

        Returns:
            Dictionary with stats
        """
        total_videos = self.video_repo.count()
        indexed_videos = self.video_repo.count_by_status("indexed")
        pending_videos = self.video_repo.count_by_status("pending")
        error_videos = self.video_repo.count_by_status("error")
        vector_stats = self.vector_store.get_stats()

        return {
            "videos": {
                "total": total_videos,
                "indexed": indexed_videos,
                "pending": pending_videos,
                "error": error_videos,
            },
            "chunks": {
                "total": vector_stats["total_chunks"],
            },
            "vector_store": vector_stats,
        }
