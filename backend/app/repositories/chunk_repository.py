"""
Chunk Repository for vector store operations.
Uses ChromaDB for similarity search and chunk storage.
"""

import logging
from datetime import date
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings
from app.models.schemas import SearchFilters, SearchResult, TranscriptionChunk

logger = logging.getLogger(__name__)

# Global ChromaDB client
_chroma_client = None


def get_chroma_client():
    """Get or create ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


class ChunkRepository:
    """
    Repository for chunk operations using ChromaDB vector store.

    ChromaDB is simpler than Qdrant - no server needed, just a local folder.
    """

    def __init__(self, client: Optional[chromadb.ClientAPI] = None):
        """
        Initialize ChunkRepository.

        Args:
            client: Optional ChromaDB client instance (for testing)
        """
        settings = get_settings()
        self.settings = settings
        self.client = client or get_chroma_client()
        self.collection_name = settings.chroma_collection_name
        self._ensure_collection_exists()

    def _ensure_collection_exists(self):
        """Create or get collection."""
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},  # Use cosine similarity
        )

    def upsert_chunk(self, chunk: TranscriptionChunk) -> bool:
        """
        Insert or update a single chunk.

        Args:
            chunk: TranscriptionChunk to upsert

        Returns:
            True if successful
        """
        if not chunk.embedding:
            raise ValueError("Chunk must have an embedding")

        metadata = {
            "video_id": chunk.video_id,
            "video_title": chunk.video_title,
            "video_url": chunk.video_url or "",
            "notion_url": chunk.notion_url or "",
            "timestamp_start": chunk.timestamp_start,
            "timestamp_end": chunk.timestamp_end,
            "timestamp_seconds": chunk.timestamp_seconds,
            "meeting_date": chunk.meeting_date.isoformat() if chunk.meeting_date else "",
            "participants": ",".join(chunk.participants) if chunk.participants else "",
            "project": chunk.project or "",
            "tags": ",".join(chunk.tags) if chunk.tags else "",
        }

        self.collection.upsert(
            ids=[chunk.chunk_id],
            embeddings=[chunk.embedding],
            documents=[chunk.content],
            metadatas=[metadata],
        )
        return True

    def upsert_batch(self, chunks: List[TranscriptionChunk]) -> int:
        """
        Insert or update multiple chunks.

        Args:
            chunks: List of TranscriptionChunk to upsert

        Returns:
            Number of chunks upserted
        """
        if not chunks:
            return 0

        ids = []
        embeddings = []
        documents = []
        metadatas = []

        for chunk in chunks:
            if not chunk.embedding:
                continue

            ids.append(chunk.chunk_id)
            embeddings.append(chunk.embedding)
            documents.append(chunk.content)
            metadatas.append({
                "video_id": chunk.video_id,
                "video_title": chunk.video_title,
                "video_url": chunk.video_url or "",
                "notion_url": chunk.notion_url or "",
                "timestamp_start": chunk.timestamp_start,
                "timestamp_end": chunk.timestamp_end,
                "timestamp_seconds": chunk.timestamp_seconds,
                "meeting_date": chunk.meeting_date.isoformat() if chunk.meeting_date else "",
                "participants": ",".join(chunk.participants) if chunk.participants else "",
                "project": chunk.project or "",
                "tags": ",".join(chunk.tags) if chunk.tags else "",
            })

        if ids:
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )

        logger.info(f"Upserted {len(ids)} chunks to ChromaDB")
        return len(ids)

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        filters: Optional[SearchFilters] = None,
    ) -> List[SearchResult]:
        """
        Search for similar chunks.

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            filters: Optional search filters

        Returns:
            List of SearchResult instances
        """
        where_filter = self._build_filter(filters) if filters else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        search_results = []

        if results and results["ids"] and results["ids"][0]:
            for i, chunk_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                document = results["documents"][0][i] if results["documents"] else ""
                distance = results["distances"][0][i] if results["distances"] else 0

                # Convert distance to similarity score (ChromaDB returns distance, not similarity)
                # For cosine distance: similarity = 1 - distance
                score = 1 - distance

                # Parse participants back to list
                participants = []
                if metadata.get("participants"):
                    participants = metadata["participants"].split(",")

                # Parse meeting date
                meeting_date_val = None
                if metadata.get("meeting_date"):
                    try:
                        meeting_date_val = date.fromisoformat(metadata["meeting_date"])
                    except:
                        pass

                search_results.append(
                    SearchResult(
                        chunk_id=chunk_id,
                        video_id=metadata.get("video_id", ""),
                        video_title=metadata.get("video_title", ""),
                        video_url=metadata.get("video_url") or None,
                        content=document,
                        timestamp_start=metadata.get("timestamp_start", "00:00:00"),
                        timestamp_seconds=int(metadata.get("timestamp_seconds", 0)),
                        meeting_date=meeting_date_val,
                        participants=participants,
                        project=metadata.get("project") or None,
                        score=score,
                    )
                )

        return search_results

    def _build_filter(self, filters: SearchFilters) -> Optional[Dict]:
        """
        Build ChromaDB filter from SearchFilters.

        Args:
            filters: SearchFilters instance

        Returns:
            ChromaDB where filter dict
        """
        conditions = []

        if filters.project:
            conditions.append({"project": {"$eq": filters.project}})

        if filters.video_id:
            conditions.append({"video_id": {"$eq": filters.video_id}})

        # ChromaDB doesn't support complex date range queries easily
        # We'll filter by exact date if provided
        if filters.meeting_date_start:
            conditions.append({"meeting_date": {"$gte": filters.meeting_date_start.isoformat()}})

        if filters.meeting_date_end:
            conditions.append({"meeting_date": {"$lte": filters.meeting_date_end.isoformat()}})

        if not conditions:
            return None

        if len(conditions) == 1:
            return conditions[0]

        return {"$and": conditions}

    def delete_by_video(self, video_id: str) -> bool:
        """
        Delete all chunks for a video.

        Args:
            video_id: Video ID to delete chunks for

        Returns:
            True if successful
        """
        # Get all chunks for this video
        results = self.collection.get(
            where={"video_id": {"$eq": video_id}},
            include=[],
        )

        if results and results["ids"]:
            self.collection.delete(ids=results["ids"])
            logger.info(f"Deleted {len(results['ids'])} chunks for video {video_id}")

        return True

    def count_by_video(self, video_id: str) -> int:
        """
        Count chunks for a video.

        Args:
            video_id: Video ID to count chunks for

        Returns:
            Number of chunks
        """
        results = self.collection.get(
            where={"video_id": {"$eq": video_id}},
            include=[],
        )

        return len(results["ids"]) if results and results["ids"] else 0

    def count_total(self) -> int:
        """
        Count total chunks in collection.

        Returns:
            Total number of chunks
        """
        return self.collection.count()

    def get_collection_info(self) -> Dict[str, Any]:
        """
        Get collection information.

        Returns:
            Dictionary with collection info
        """
        return {
            "name": self.collection_name,
            "points_count": self.collection.count(),
            "status": "ready",
        }
