"""
Health check routes - Simplified for local stack.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app import __version__
from app.core.dependencies import get_db
from app.models.schemas import HealthCheck

router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint.

    Returns system health status.
    """
    # Check SQLite database
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    # Check ChromaDB
    vector_status = "healthy"
    try:
        from app.repositories.chunk_repository import ChunkRepository
        repo = ChunkRepository()
        repo.get_collection_info()
    except Exception:
        vector_status = "unhealthy"

    return HealthCheck(
        status="healthy" if db_status == "healthy" and vector_status == "healthy" else "degraded",
        version=__version__,
        database=db_status,
        vector_store=vector_status,
        redis="not_used",  # Redis removed from simplified stack
    )


@router.get("/health/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Readiness probe.

    Returns 200 if the service is ready to accept traffic.
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:
        return {"status": "not_ready", "error": str(e)}


@router.get("/health/live")
async def liveness_check():
    """
    Liveness probe.

    Returns 200 if the service is alive.
    """
    return {"status": "alive"}
