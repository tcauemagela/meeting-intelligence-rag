"""
Pydantic Schemas for request/response validation.
Follows Interface Segregation Principle - specific schemas for specific uses.
"""

from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, HttpUrl


# ============== User Schemas ==============


class UserBase(BaseModel):
    """Base user schema with common fields."""

    email: EmailStr
    name: Optional[str] = None


class UserCreate(UserBase):
    """Schema for creating a new user."""

    provider: Optional[str] = None
    provider_id: Optional[str] = None


class UserResponse(UserBase):
    """Schema for user response."""

    id: UUID
    avatar_url: Optional[str] = None
    is_active: bool = True
    last_login_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============== Video Schemas ==============


class VideoBase(BaseModel):
    """Base video schema with common fields."""

    title: str
    video_url: Optional[str] = None
    notion_url: Optional[str] = None
    meeting_date: Optional[date] = None
    duration_minutes: Optional[int] = None
    participants: Optional[List[str]] = []
    project: Optional[str] = None
    tags: Optional[List[str]] = []


class VideoCreate(VideoBase):
    """Schema for creating a new video."""

    notion_page_id: str


class VideoUpdate(BaseModel):
    """Schema for updating a video."""

    title: Optional[str] = None
    status: Optional[str] = None
    chunk_count: Optional[int] = None
    indexed_at: Optional[datetime] = None


class VideoResponse(VideoBase):
    """Schema for video response."""

    id: UUID
    notion_page_id: str
    status: str
    chunk_count: int
    indexed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Conversation Schemas ==============


class ConversationBase(BaseModel):
    """Base conversation schema."""

    title: Optional[str] = None


class ConversationCreate(ConversationBase):
    """Schema for creating a conversation."""

    pass


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""

    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============== Message Schemas ==============


class MessageBase(BaseModel):
    """Base message schema."""

    role: str
    content: str


class MessageCreate(MessageBase):
    """Schema for creating a message."""

    sources: Optional[List[dict]] = None
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None


class MessageResponse(MessageBase):
    """Schema for message response."""

    id: UUID
    conversation_id: UUID
    sources: Optional[List[dict]] = None
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============== Chat Schemas ==============


class Source(BaseModel):
    """Schema for a source citation in chat responses."""

    video_title: str
    video_url: Optional[str] = None
    timestamp: str  # "12:34"
    timestamp_seconds: int  # 754
    deep_link: str  # "https://video.url#t=754"
    excerpt: str  # Relevant transcription excerpt
    relevance_score: float  # Similarity score


class ChatRequest(BaseModel):
    """Schema for chat request."""

    message: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[UUID] = None
    filters: Optional[dict] = None  # Optional metadata filters


class ChatResponse(BaseModel):
    """Schema for chat response."""

    response: str
    conversation_id: UUID
    sources: List[Source]
    tokens_used: int
    latency_ms: int


# ============== Transcription Schemas ==============


class TranscriptSegment(BaseModel):
    """Schema for a single transcription segment."""

    timestamp: str  # "00:12:34"
    timestamp_seconds: int  # 754
    speaker: Optional[str] = None
    text: str


class TranscriptionChunk(BaseModel):
    """Schema for a transcription chunk for indexing."""

    # Identification
    chunk_id: str
    video_id: str

    # Content
    content: str

    # Timestamps
    timestamp_start: str  # "00:12:34"
    timestamp_end: str  # "00:13:34"
    timestamp_seconds: int  # 754 (for deep links)

    # Video metadata
    video_title: str
    video_url: Optional[str] = None
    notion_url: Optional[str] = None
    meeting_date: Optional[date] = None

    # Contextual metadata
    participants: List[str] = []
    project: Optional[str] = None
    tags: List[str] = []

    # Processing metadata
    created_at: Optional[datetime] = None
    embedding: Optional[List[float]] = None


# ============== Search Schemas ==============


class SearchFilters(BaseModel):
    """Schema for search filters."""

    meeting_date_start: Optional[date] = None
    meeting_date_end: Optional[date] = None
    participants: Optional[List[str]] = None
    project: Optional[str] = None
    tags: Optional[List[str]] = None
    video_id: Optional[str] = None


class SearchResult(BaseModel):
    """Schema for a search result."""

    chunk_id: str
    video_id: str
    video_title: str
    video_url: Optional[str] = None
    content: str
    timestamp_start: str
    timestamp_seconds: int
    meeting_date: Optional[date] = None
    participants: List[str] = []
    project: Optional[str] = None
    score: float


# ============== Sync Schemas ==============


class SyncStatus(BaseModel):
    """Schema for sync status response."""

    id: UUID
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    pages_processed: int
    chunks_created: int
    errors: Optional[List[str]] = None


# ============== Health Schemas ==============


class HealthCheck(BaseModel):
    """Schema for health check response."""

    status: str
    version: str
    database: str
    vector_store: str
    redis: str


# ============== Auth Schemas ==============


class Token(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseModel):
    """Schema for JWT token payload."""

    sub: str  # user_id
    email: str
    name: Optional[str] = None
    exp: int
