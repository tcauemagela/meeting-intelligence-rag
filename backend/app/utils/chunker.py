"""
Temporal Chunker - Creates time-based chunks from transcription segments.
"""

import hashlib
import logging
from datetime import date
from typing import List, Optional

from app.config import get_settings
from app.models.schemas import TranscriptSegment, TranscriptionChunk

logger = logging.getLogger(__name__)


class TemporalChunker:
    """
    Chunker that groups transcription segments by time windows.

    Unlike traditional token-based chunking, this preserves temporal
    information for precise video timestamp references.
    """

    def __init__(
        self,
        chunk_duration_seconds: Optional[int] = None,
        overlap_seconds: Optional[int] = None,
        min_tokens: Optional[int] = None,
    ):
        """
        Initialize TemporalChunker.

        Args:
            chunk_duration_seconds: Duration of each chunk in seconds
            overlap_seconds: Overlap between chunks in seconds
            min_tokens: Minimum tokens for a valid chunk
        """
        settings = get_settings()
        self.chunk_duration = chunk_duration_seconds or settings.chunk_duration_seconds
        self.overlap = overlap_seconds or settings.chunk_overlap_seconds
        self.min_tokens = min_tokens or settings.min_chunk_tokens

    def create_chunks(
        self,
        segments: List[TranscriptSegment],
        video_id: str,
        video_title: str,
        video_url: Optional[str] = None,
        notion_url: Optional[str] = None,
        meeting_date: Optional[date] = None,
        participants: List[str] = None,
        project: Optional[str] = None,
        tags: List[str] = None,
    ) -> List[TranscriptionChunk]:
        """
        Create temporal chunks from transcription segments.

        Args:
            segments: List of TranscriptSegment
            video_id: Video ID
            video_title: Video title
            video_url: Video URL
            notion_url: Notion page URL
            meeting_date: Meeting date
            participants: List of participants
            project: Project name
            tags: List of tags

        Returns:
            List of TranscriptionChunk
        """
        if not segments:
            return []

        participants = participants or []
        tags = tags or []

        # Sort segments by timestamp
        sorted_segments = sorted(segments, key=lambda s: s.timestamp_seconds)

        # Get total duration
        if sorted_segments:
            total_duration = sorted_segments[-1].timestamp_seconds
        else:
            total_duration = 0

        chunks = []
        step = self.chunk_duration - self.overlap
        current_start = 0

        while current_start <= total_duration:
            chunk_end = current_start + self.chunk_duration

            # Get segments in this time window
            window_segments = [
                s for s in sorted_segments
                if current_start <= s.timestamp_seconds < chunk_end
            ]

            if window_segments:
                # Build chunk content
                content_parts = []
                for seg in window_segments:
                    if seg.speaker:
                        content_parts.append(f"{seg.speaker}: {seg.text}")
                    else:
                        content_parts.append(seg.text)

                content = " ".join(content_parts)

                # Skip if too short
                if len(content.split()) < self.min_tokens:
                    current_start += step
                    continue

                # Generate chunk ID
                chunk_id = self._generate_chunk_id(video_id, current_start)

                # Format timestamps
                timestamp_start = self._seconds_to_timestamp(current_start)
                timestamp_end = self._seconds_to_timestamp(min(chunk_end, total_duration))

                chunk = TranscriptionChunk(
                    chunk_id=chunk_id,
                    video_id=video_id,
                    content=content,
                    timestamp_start=timestamp_start,
                    timestamp_end=timestamp_end,
                    timestamp_seconds=current_start,
                    video_title=video_title,
                    video_url=video_url,
                    notion_url=notion_url,
                    meeting_date=meeting_date,
                    participants=participants,
                    project=project,
                    tags=tags,
                )
                chunks.append(chunk)

            current_start += step

        logger.info(f"Created {len(chunks)} chunks from {len(segments)} segments")
        return chunks

    def _generate_chunk_id(self, video_id: str, timestamp_seconds: int) -> str:
        """
        Generate a unique chunk ID.

        Args:
            video_id: Video ID
            timestamp_seconds: Chunk start timestamp in seconds

        Returns:
            Unique chunk ID
        """
        content = f"{video_id}:{timestamp_seconds}"
        return hashlib.sha256(content.encode()).hexdigest()[:32]

    def _seconds_to_timestamp(self, seconds: int) -> str:
        """
        Convert seconds to timestamp string.

        Args:
            seconds: Time in seconds

        Returns:
            Timestamp in format HH:MM:SS
        """
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _timestamp_to_seconds(self, timestamp: str) -> int:
        """
        Convert timestamp string to seconds.

        Args:
            timestamp: Timestamp in format HH:MM:SS or MM:SS

        Returns:
            Time in seconds
        """
        parts = timestamp.split(":")
        if len(parts) == 3:
            hours, minutes, seconds = map(int, parts)
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:
            minutes, seconds = map(int, parts)
            return minutes * 60 + seconds
        else:
            return 0
