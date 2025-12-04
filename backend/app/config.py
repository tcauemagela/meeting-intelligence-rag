"""
Configuration module using Pydantic Settings.
Simplified stack: SQLite + ChromaDB + No Redis.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings

# Base directory for data files
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "Meeting Intelligence RAG"
    environment: str = "development"
    debug: bool = True
    secret_key: str = "your-secret-key-change-in-production"
    log_level: str = "INFO"

    # Notion (REQUIRED)
    notion_api_key: str = ""
    notion_database_id: str = ""

    # OpenAI - Embeddings (REQUIRED)
    openai_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    # Anthropic - LLM (REQUIRED)
    anthropic_api_key: str = ""
    llm_model: str = "claude-3-sonnet-20240229"

    # SQLite Database (local file, no config needed)
    database_path: str = str(DATA_DIR / "database.sqlite")

    # ChromaDB (local folder, no config needed)
    chroma_path: str = str(DATA_DIR / "chroma_data")
    chroma_collection_name: str = "meetings"

    # JWT (simple auth)
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60 * 24 * 7  # 7 days

    # Chunking
    chunk_duration_seconds: int = 60
    chunk_overlap_seconds: int = 15
    min_chunk_tokens: int = 50

    # RAG
    retrieval_top_k: int = 10
    rerank_top_k: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
