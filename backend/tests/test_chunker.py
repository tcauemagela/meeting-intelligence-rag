"""
Tests for the Temporal Chunker.
"""

import pytest
from datetime import date

from app.utils.chunker import TemporalChunker
from app.models.schemas import TranscriptSegment


class TestTemporalChunker:
    """Tests for TemporalChunker."""

    @pytest.fixture
    def chunker(self):
        """Create a chunker with test settings."""
        return TemporalChunker(
            chunk_duration_seconds=60,
            overlap_seconds=15,
            min_tokens=10,
        )

    @pytest.fixture
    def sample_segments(self):
        """Create sample transcript segments."""
        return [
            TranscriptSegment(
                timestamp="00:00:00",
                timestamp_seconds=0,
                speaker="João",
                text="Olá pessoal, vamos começar a reunião.",
            ),
            TranscriptSegment(
                timestamp="00:00:30",
                timestamp_seconds=30,
                speaker="Maria",
                text="Oi João, estamos todos aqui.",
            ),
            TranscriptSegment(
                timestamp="00:01:00",
                timestamp_seconds=60,
                speaker="João",
                text="Ótimo, o primeiro ponto é sobre o deploy.",
            ),
            TranscriptSegment(
                timestamp="00:01:30",
                timestamp_seconds=90,
                speaker="Pedro",
                text="Sim, precisamos definir a data.",
            ),
            TranscriptSegment(
                timestamp="00:02:00",
                timestamp_seconds=120,
                speaker="Maria",
                text="Sugiro sexta-feira para o deploy.",
            ),
        ]

    def test_create_chunks(self, chunker, sample_segments):
        """Test chunk creation from segments."""
        chunks = chunker.create_chunks(
            segments=sample_segments,
            video_id="test-video-123",
            video_title="Test Meeting",
            meeting_date=date.today(),
        )

        assert len(chunks) > 0
        assert all(chunk.video_id == "test-video-123" for chunk in chunks)
        assert all(chunk.video_title == "Test Meeting" for chunk in chunks)

    def test_chunk_content(self, chunker, sample_segments):
        """Test that chunk content includes speaker names."""
        chunks = chunker.create_chunks(
            segments=sample_segments,
            video_id="test-video-123",
            video_title="Test Meeting",
        )

        first_chunk = chunks[0]
        assert "João:" in first_chunk.content
        assert "Olá pessoal" in first_chunk.content

    def test_timestamp_format(self, chunker, sample_segments):
        """Test timestamp formatting."""
        chunks = chunker.create_chunks(
            segments=sample_segments,
            video_id="test-video-123",
            video_title="Test Meeting",
        )

        for chunk in chunks:
            # Timestamp should be in HH:MM:SS format
            assert len(chunk.timestamp_start.split(":")) == 3
            assert len(chunk.timestamp_end.split(":")) == 3

    def test_empty_segments(self, chunker):
        """Test with empty segments list."""
        chunks = chunker.create_chunks(
            segments=[],
            video_id="test-video-123",
            video_title="Test Meeting",
        )

        assert chunks == []

    def test_chunk_id_uniqueness(self, chunker, sample_segments):
        """Test that chunk IDs are unique."""
        chunks = chunker.create_chunks(
            segments=sample_segments,
            video_id="test-video-123",
            video_title="Test Meeting",
        )

        chunk_ids = [chunk.chunk_id for chunk in chunks]
        assert len(chunk_ids) == len(set(chunk_ids))

    def test_seconds_to_timestamp(self, chunker):
        """Test timestamp conversion."""
        assert chunker._seconds_to_timestamp(0) == "00:00:00"
        assert chunker._seconds_to_timestamp(65) == "00:01:05"
        assert chunker._seconds_to_timestamp(3661) == "01:01:01"

    def test_timestamp_to_seconds(self, chunker):
        """Test reverse timestamp conversion."""
        assert chunker._timestamp_to_seconds("00:00:00") == 0
        assert chunker._timestamp_to_seconds("00:01:05") == 65
        assert chunker._timestamp_to_seconds("01:01:01") == 3661
        assert chunker._timestamp_to_seconds("01:05") == 65  # MM:SS format
