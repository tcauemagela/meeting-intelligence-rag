"""
Vector Store Service - Abstraction layer for vector database operations.
Uses ChromaDB via ChunkRepository.
"""

import logging
from typing import List, Optional

from app.config import get_settings
from app.models.schemas import SearchFilters, SearchResult, TranscriptionChunk
from app.repositories.chunk_repository import ChunkRepository
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)


class VectorStoreService:
    """
    Service for vector store operations.

    Provides a clean interface over ChromaDB operations.
    """

    def __init__(
        self,
        chunk_repository: Optional[ChunkRepository] = None,
        embedding_service: Optional[EmbeddingService] = None,
    ):
        """
        Initialize VectorStoreService.

        Args:
            chunk_repository: ChunkRepository instance
            embedding_service: EmbeddingService instance
        """
        self.chunk_repo = chunk_repository or ChunkRepository()
        self.embedding_service = embedding_service or EmbeddingService()
        self.settings = get_settings()

    def index_chunks(self, chunks: List[TranscriptionChunk]) -> int:
        """
        Index multiple chunks with embeddings.

        Args:
            chunks: List of TranscriptionChunk to index

        Returns:
            Number of chunks indexed
        """
        if not chunks:
            return 0

        # Generate embeddings for all chunks
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embedding_service.embed_batch(texts)

        # Attach embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        # Upsert to vector store
        count = self.chunk_repo.upsert_batch(chunks)
        logger.info(f"Indexed {count} chunks")
        return count

    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        filters: Optional[SearchFilters] = None,
    ) -> List[SearchResult]:
        """
        Search for similar chunks.

        Args:
            query: Search query
            top_k: Number of results to return
            filters: Optional search filters

        Returns:
            List of SearchResult
        """
        top_k = top_k or self.settings.retrieval_top_k

        # Generate query embedding
        query_embedding = self.embedding_service.embed_query(query)

        # Search vector store
        results = self.chunk_repo.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filters=filters,
        )

        logger.info(f"Found {len(results)} results for query")
        return results

    def delete_video_chunks(self, video_id: str) -> bool:
        """
        Delete all chunks for a video.

        Args:
            video_id: Video ID

        Returns:
            True if successful
        """
        result = self.chunk_repo.delete_by_video(video_id)
        logger.info(f"Deleted chunks for video {video_id}")
        return result

    def get_video_chunk_count(self, video_id: str) -> int:
        """
        Get chunk count for a video.

        Args:
            video_id: Video ID

        Returns:
            Number of chunks
        """
        return self.chunk_repo.count_by_video(video_id)

    def get_stats(self) -> dict:
        """
        Get vector store statistics.

        Returns:
            Dictionary with stats
        """
        info = self.chunk_repo.get_collection_info()
        return {
            "collection": info["name"],
            "total_chunks": info["points_count"],
            "status": info["status"],
        }
