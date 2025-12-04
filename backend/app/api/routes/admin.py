"""
Admin routes - Video management and sync operations.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db, get_ingestion_service
from app.models.database import User
from app.models.schemas import SyncStatus, VideoResponse
from app.repositories.video_repository import VideoRepository
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.get("/videos", response_model=List[VideoResponse])
async def list_videos(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = Query(None, alias="status"),
    project: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List indexed videos.

    Supports filtering by status and project.
    """
    video_repo = VideoRepository(db)

    if status_filter:
        if status_filter == "indexed":
            videos = video_repo.list_indexed(skip=skip, limit=limit)
        elif status_filter == "pending":
            videos = video_repo.list_pending()
        else:
            videos = video_repo.get_all(skip=skip, limit=limit)
    elif project:
        videos = video_repo.list_by_project(project)
    else:
        videos = video_repo.get_all(skip=skip, limit=limit)

    return [
        VideoResponse(
            id=v.id,
            notion_page_id=v.notion_page_id,
            title=v.title,
            video_url=v.video_url,
            notion_url=v.notion_url,
            meeting_date=v.meeting_date,
            duration_minutes=v.duration_minutes,
            participants=v.participants or [],
            project=v.project,
            tags=v.tags or [],
            status=v.status,
            chunk_count=v.chunk_count,
            indexed_at=v.indexed_at,
            created_at=v.created_at,
            updated_at=v.updated_at,
        )
        for v in videos
    ]


@router.get("/videos/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get video details.
    """
    video_repo = VideoRepository(db)
    video = video_repo.get_by_id(video_id)

    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found",
        )

    return VideoResponse(
        id=video.id,
        notion_page_id=video.notion_page_id,
        title=video.title,
        video_url=video.video_url,
        notion_url=video.notion_url,
        meeting_date=video.meeting_date,
        duration_minutes=video.duration_minutes,
        participants=video.participants or [],
        project=video.project,
        tags=video.tags or [],
        status=video.status,
        chunk_count=video.chunk_count,
        indexed_at=video.indexed_at,
        created_at=video.created_at,
        updated_at=video.updated_at,
    )


@router.post("/videos/{video_id}/reindex")
async def reindex_video(
    video_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    """
    Reindex a specific video.

    Fetches fresh content from Notion and regenerates embeddings.
    """
    try:
        result = ingestion_service.reindex_video(video_id)
        return {
            "message": "Video reindexed successfully",
            "chunks_created": result["chunks_created"],
            "status": result["status"],
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reindex failed: {str(e)}",
        )


@router.post("/sync")
async def trigger_sync(
    background_tasks: BackgroundTasks,
    since: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    """
    Trigger a manual sync from Notion.

    Can optionally specify a datetime to only sync pages modified after that time.
    """
    def run_sync():
        ingestion_service.sync_from_notion(since=since)

    background_tasks.add_task(run_sync)

    return {
        "message": "Sync started",
        "since": since.isoformat() if since else "full sync",
    }


@router.get("/sync/status")
async def get_sync_status(
    current_user: User = Depends(get_current_user),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    """
    Get the status of the last sync operation.
    """
    return ingestion_service.get_sync_status()


@router.get("/stats")
async def get_stats(
    current_user: User = Depends(get_current_user),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    """
    Get ingestion statistics.
    """
    return ingestion_service.get_stats()


@router.get("/projects")
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get list of unique projects.
    """
    video_repo = VideoRepository(db)
    projects = video_repo.get_unique_projects()
    return {"projects": projects}


@router.get("/participants")
async def list_participants(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get list of unique participants.
    """
    video_repo = VideoRepository(db)
    participants = video_repo.get_unique_participants()
    return {"participants": participants}
