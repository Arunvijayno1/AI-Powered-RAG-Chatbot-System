"""
History Router - fetch chat messages for a session
"""

from fastapi import APIRouter, Depends, HTTPException
from app.routers.auth import get_current_user
from app.database.mongo import get_db

router = APIRouter()


@router.get("/{session_id}")
async def get_history(
    session_id: str,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
):
    """Fetch all messages for a session (verifies ownership)."""
    db = get_db()

    session = await db.sessions.find_one(
        {"_id": session_id, "user_id": current_user["sub"]}
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 1, "role": 1, "content": 1, "created_at": 1, "sources": 1, "feedback": 1},
    ).sort("created_at", 1).limit(limit).to_list(None)

    return {
        "session_id": session_id,
        "title": session.get("title", "Untitled"),
        "messages": [
            {
                "id": str(m["_id"]),
                "role": m["role"],
                "content": m["content"],
                "created_at": m["created_at"],
                "sources": m.get("sources", []),
                "feedback": m.get("feedback"),
            }
            for m in messages
        ],
    }
