"""
Memory models — short-term, long-term, and semantic memory.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MemoryType(str, Enum):
    FACT = "fact"               # User preference / biographical fact
    GOAL = "goal"               # User goal / intent
    INTERACTION = "interaction" # Past Q&A pair compressed
    SUMMARY = "summary"         # Session summary


class MemoryStore(BaseModel):
    content: str = Field(..., min_length=1)
    memory_type: MemoryType = MemoryType.FACT
    importance: float = Field(default=0.5, ge=0.0, le=1.0)


class MemoryOut(BaseModel):
    id: str
    user_id: str
    content: str
    memory_type: MemoryType
    importance: float
    created_at: datetime
    last_accessed: Optional[datetime]
    access_count: int = 0


class MemoryRetrieveRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


# ─── DB schema ───────────────────────────────────────────────────────────────

MEMORY_SCHEMA = {
    "user_id": str,
    "content": str,
    "memory_type": str,         # "fact" | "goal" | "interaction" | "summary"
    "importance": float,        # 0.0 - 1.0
    "embedding_id": str,        # Pinecone vector ID
    "created_at": datetime,
    "last_accessed": datetime,
    "access_count": int,
}
