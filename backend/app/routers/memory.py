"""Memory Router"""

from fastapi import APIRouter, Depends, HTTPException
from app.routers.auth import get_current_user
from app.database.mongo import get_db
from app.models.memory import MemoryStore, MemoryRetrieveRequest
from app.services.memory_service import (
    store_long_term_memory,
    get_long_term_memories,
    retrieve_relevant_memories,
)

router = APIRouter()


@router.post("/store")
async def store_memory(
    data: MemoryStore,
    current_user: dict = Depends(get_current_user),
):
    """Manually store a memory for the current user."""
    mem_id = await store_long_term_memory(
        user_id=current_user["sub"],
        content=data.content,
        memory_type=data.memory_type,
        importance=data.importance,
    )
    return {"memory_id": mem_id, "message": "Memory stored"}


@router.get("/retrieve")
async def retrieve_memories(
    query: str,
    top_k: int = 5,
    current_user: dict = Depends(get_current_user),
):
    """Retrieve semantically relevant memories for a query."""
    memories = await retrieve_relevant_memories(
        user_id=current_user["sub"],
        query=query,
        top_k=top_k,
    )
    return {"memories": memories}


@router.get("/list")
async def list_memories(
    limit: int = 20,
    current_user: dict = Depends(get_current_user),
):
    """List all memories for the current user."""
    memories = await get_long_term_memories(
        user_id=current_user["sub"], limit=limit
    )
    return {
        "memories": [
            {
                "id": str(m["_id"]),
                "content": m["content"],
                "memory_type": m["memory_type"],
                "importance": m["importance"],
                "created_at": m["created_at"],
            }
            for m in memories
        ]
    }


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a specific memory."""
    db = get_db()
    result = await db.memories.delete_one(
        {"_id": memory_id, "user_id": current_user["sub"]}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"message": "Memory deleted"}
