"""
Admin Router
Dashboard stats and monitoring endpoints.
Requires admin role.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from app.routers.auth import require_admin
from app.database.mongo import get_db

router = APIRouter()


@router.get("/stats")
async def get_stats(admin: dict = Depends(require_admin)):
    """Return aggregated system statistics for the admin dashboard."""
    db = get_db()
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)

    total_users = await db.users.count_documents({})
    total_sessions = await db.sessions.count_documents({})
    total_messages = await db.messages.count_documents({})
    total_documents = await db.documents.count_documents({})
    total_memories = await db.memories.count_documents({})

    messages_today = await db.messages.count_documents(
        {"created_at": {"$gte": day_ago}}
    )
    messages_week = await db.messages.count_documents(
        {"created_at": {"$gte": week_ago}}
    )
    new_users_week = await db.users.count_documents(
        {"created_at": {"$gte": week_ago}}
    )

    # Feedback breakdown
    thumbs_up = await db.messages.count_documents({"feedback": "up"})
    thumbs_down = await db.messages.count_documents({"feedback": "down"})

    return {
        "totals": {
            "users": total_users,
            "sessions": total_sessions,
            "messages": total_messages,
            "documents": total_documents,
            "memories": total_memories,
        },
        "activity": {
            "messages_today": messages_today,
            "messages_this_week": messages_week,
            "new_users_this_week": new_users_week,
        },
        "feedback": {
            "thumbs_up": thumbs_up,
            "thumbs_down": thumbs_down,
            "satisfaction_rate": (
                round(thumbs_up / (thumbs_up + thumbs_down) * 100, 1)
                if (thumbs_up + thumbs_down) > 0
                else None
            ),
        },
    }


@router.get("/users")
async def list_users(
    limit: int = 50,
    admin: dict = Depends(require_admin),
):
    """List all users (admin only)."""
    db = get_db()
    users = await db.users.find(
        {},
        {"hashed_password": 0},  # Never return password hashes
    ).sort("created_at", -1).limit(limit).to_list(None)

    return [
        {
            "id": str(u["_id"]),
            "username": u["username"],
            "email": u["email"],
            "role": u.get("role", "user"),
            "is_active": u.get("is_active", True),
            "created_at": u["created_at"],
        }
        for u in users
    ]
