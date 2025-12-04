"""
Video Repository for video/meeting data access operations.
Extends BaseRepository with video-specific queries.
"""

from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.models.database import Video
from app.models.schemas import VideoCreate, VideoUpdate
from app.repositories.base_repository import BaseRepository


class VideoRepository(BaseRepository[Video]):
    """Repository for Video model operations."""

    def __init__(self, db: Session):
        """Initialize VideoRepository."""
        super().__init__(Video, db)

    def get_by_notion_id(self, notion_page_id: str) -> Optional[Video]:
        """
        Get video by Notion page ID.

        Args:
            notion_page_id: Notion page ID

        Returns:
            Video instance or None if not found
        """
        return self.db.query(Video).filter(Video.notion_page_id == notion_page_id).first()

    def create_video(self, video_data: VideoCreate) -> Video:
        """
        Create a new video record.

        Args:
            video_data: VideoCreate schema with video data

        Returns:
            Created Video instance
        """
        return self.create(video_data.model_dump())

    def update_video(self, video_id, video_data: VideoUpdate) -> Optional[Video]:
        """
        Update a video record.

        Args:
            video_id: UUID of the video
            video_data: VideoUpdate schema with fields to update

        Returns:
            Updated Video instance or None if not found
        """
        update_dict = video_data.model_dump(exclude_unset=True)
        return self.update(video_id, update_dict)

    def list_pending(self) -> List[Video]:
        """
        List all videos with pending status.

        Returns:
            List of pending Video instances
        """
        return self.db.query(Video).filter(Video.status == "pending").all()

    def list_indexed(self, skip: int = 0, limit: int = 100) -> List[Video]:
        """
        List all indexed videos.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of indexed Video instances
        """
        return (
            self.db.query(Video)
            .filter(Video.status == "indexed")
            .order_by(Video.meeting_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_by_date_range(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Video]:
        """
        List videos within a date range.

        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            List of Video instances within the date range
        """
        query = self.db.query(Video).filter(Video.status == "indexed")

        if start_date:
            query = query.filter(Video.meeting_date >= start_date)
        if end_date:
            query = query.filter(Video.meeting_date <= end_date)

        return query.order_by(Video.meeting_date.desc()).all()

    def list_by_project(self, project: str) -> List[Video]:
        """
        List videos by project.

        Args:
            project: Project name

        Returns:
            List of Video instances for the project
        """
        return (
            self.db.query(Video)
            .filter(Video.status == "indexed", Video.project == project)
            .order_by(Video.meeting_date.desc())
            .all()
        )

    def list_by_participant(self, participant: str) -> List[Video]:
        """
        List videos containing a specific participant.

        Args:
            participant: Participant name

        Returns:
            List of Video instances with the participant
        """
        return (
            self.db.query(Video)
            .filter(Video.status == "indexed", Video.participants.contains([participant]))
            .order_by(Video.meeting_date.desc())
            .all()
        )

    def list_by_tags(self, tags: List[str]) -> List[Video]:
        """
        List videos containing any of the specified tags.

        Args:
            tags: List of tags to search for

        Returns:
            List of Video instances with matching tags
        """
        return (
            self.db.query(Video)
            .filter(Video.status == "indexed", Video.tags.overlap(tags))
            .order_by(Video.meeting_date.desc())
            .all()
        )

    def mark_indexed(self, video_id, chunk_count: int) -> Optional[Video]:
        """
        Mark a video as indexed.

        Args:
            video_id: UUID of the video
            chunk_count: Number of chunks created

        Returns:
            Updated Video instance
        """
        return self.update(
            video_id,
            {
                "status": "indexed",
                "chunk_count": chunk_count,
                "indexed_at": datetime.utcnow(),
            },
        )

    def mark_error(self, video_id) -> Optional[Video]:
        """
        Mark a video as having an error.

        Args:
            video_id: UUID of the video

        Returns:
            Updated Video instance
        """
        return self.update(video_id, {"status": "error"})

    def get_or_create_by_notion_id(self, video_data: VideoCreate) -> tuple[Video, bool]:
        """
        Get existing video by Notion ID or create a new one.

        Args:
            video_data: VideoCreate schema with video data

        Returns:
            Tuple of (Video instance, created: bool)
        """
        existing_video = self.get_by_notion_id(video_data.notion_page_id)
        if existing_video:
            return existing_video, False

        new_video = self.create_video(video_data)
        return new_video, True

    def count_by_status(self, status: str) -> int:
        """
        Count videos by status.

        Args:
            status: Video status (pending, indexed, error)

        Returns:
            Number of videos with the status
        """
        return self.db.query(Video).filter(Video.status == status).count()

    def get_unique_projects(self) -> List[str]:
        """
        Get list of unique project names.

        Returns:
            List of unique project names
        """
        results = (
            self.db.query(Video.project)
            .filter(Video.project.isnot(None))
            .distinct()
            .all()
        )
        return [r[0] for r in results]

    def get_unique_participants(self) -> List[str]:
        """
        Get list of unique participants across all videos.

        Returns:
            List of unique participant names
        """
        from sqlalchemy import func

        results = self.db.query(func.unnest(Video.participants)).distinct().all()
        return [r[0] for r in results if r[0]]
