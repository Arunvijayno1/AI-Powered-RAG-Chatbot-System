"""
User and Session Pydantic models / DB schemas.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# ─── User ───────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ─── Session ────────────────────────────────────────────────────────────────

class SessionCreate(BaseModel):
    title: Optional[str] = "New Chat"


class SessionOut(BaseModel):
    id: str
    title: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


# ─── DB document schema (stored in MongoDB) ─────────────────────────────────

USER_SCHEMA = {
    "username": str,        # unique
    "email": str,           # unique
    "hashed_password": str,
    "created_at": datetime,
    "is_active": bool,
    "role": str,            # "user" | "admin"
}

SESSION_SCHEMA = {
    "user_id": str,
    "title": str,
    "created_at": datetime,
    "updated_at": datetime,
    "message_count": int,
    "summary": str,         # LLM-generated summary for long sessions
}
