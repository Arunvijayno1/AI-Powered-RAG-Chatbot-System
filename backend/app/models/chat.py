"""
Chat message models.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class FeedbackType(str, Enum):
    THUMBS_UP = "up"
    THUMBS_DOWN = "down"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None  # If None, creates a new session


class ChatMessage(BaseModel):
    id: str
    session_id: str
    role: MessageRole
    content: str
    created_at: datetime
    sources: Optional[List[dict]] = []   # Retrieved document sources
    feedback: Optional[FeedbackType] = None
    tokens_used: Optional[int] = None


class FeedbackRequest(BaseModel):
    message_id: str
    feedback: FeedbackType


# ─── DB schema ───────────────────────────────────────────────────────────────

MESSAGE_SCHEMA = {
    "session_id": str,
    "user_id": str,
    "role": str,            # "user" | "assistant"
    "content": str,
    "created_at": datetime,
    "sources": list,        # retrieved document chunks used
    "feedback": str,        # None | "up" | "down"
    "tokens_used": int,
    "embedding_id": str,    # Pinecone vector ID (for semantic memory)
}
