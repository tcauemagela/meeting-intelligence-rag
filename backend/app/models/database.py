"""
SQLAlchemy Database Models - SQLite version.
Simplified for local file-based storage.
"""

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


def generate_uuid():
    """Generate UUID string for SQLite compatibility."""
    return str(uuid.uuid4())


class User(Base):
    """User model for authentication."""

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255))
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"


class Video(Base):
    """Video/Meeting model representing indexed meetings."""

    __tablename__ = "videos"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    notion_page_id = Column(String(255), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    video_url = Column(Text)
    notion_url = Column(Text)
    meeting_date = Column(Date, index=True)
    duration_minutes = Column(Integer)
    participants = Column(JSON)  # Store as JSON array
    project = Column(String(255), index=True)
    tags = Column(JSON)  # Store as JSON array
    status = Column(String(50), default="pending", index=True)
    chunk_count = Column(Integer, default=0)
    indexed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Video(id={self.id}, title={self.title})>"


class Conversation(Base):
    """Conversation model for chat history."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Conversation(id={self.id}, title={self.title})>"


class Message(Base):
    """Message model for individual chat messages."""

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    sources = Column(JSON)  # Array of source citations
    tokens_used = Column(Integer)
    latency_ms = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, role={self.role})>"


class SyncLog(Base):
    """Sync log model for tracking ingestion jobs."""

    __tablename__ = "sync_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    finished_at = Column(DateTime)
    status = Column(String(50), default="running")  # running, success, error
    pages_processed = Column(Integer, default=0)
    chunks_created = Column(Integer, default=0)
    errors = Column(JSON)  # Store errors as JSON array
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SyncLog(id={self.id}, status={self.status})>"


# Global engine and session factory
_engine = None
_session_factory = None


def get_engine():
    """Create or get database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        # SQLite with check_same_thread=False for multi-threaded access
        _engine = create_engine(
            f"sqlite:///{settings.database_path}",
            connect_args={"check_same_thread": False},
            echo=False,
        )
    return _engine


def get_session_factory():
    """Create or get session factory."""
    global _session_factory
    if _session_factory is None:
        engine = get_engine()
        _session_factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return _session_factory


def init_db():
    """Initialize database tables."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
