"""
Application configuration using Pydantic Settings.
All secrets loaded from environment variables — never hardcoded.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "RAG Chatbot"
    DEBUG: bool = False
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"
    EMBEDDING_DIMENSIONS: int = 3072  # text-embedding-3-large

    # Pinecone
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX_NAME: str = "rag-chatbot"

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017/ragchatbot"
    MONGODB_DB_NAME: str = "ragchatbot"

    # JWT
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    CACHE_TTL: int = 3600

    # RAG Pipeline
    TOP_K_RESULTS: int = 5
    MAX_CONTEXT_TOKENS: int = 8000
    SHORT_TERM_MEMORY_SIZE: int = 20  # last N messages kept in context
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
