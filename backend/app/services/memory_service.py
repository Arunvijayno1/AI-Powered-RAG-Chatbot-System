"""
Memory Service
Manages short-term, long-term, and semantic memory for the chatbot.

Memory Types:
  - Short-term: last N messages in current session (in-memory/MongoDB)
  - Long-term: extracted user facts, goals, preferences (MongoDB)
  - Semantic: past conversations embedded & stored in Pinecone
"""

import uuid
from datetime import datetime
from typing import List, Dict, Optional
from openai import AsyncOpenAI

from app.config import settings
from app.database.mongo import get_db
from app.services.embedding_service import get_embedding
from app.services.pinecone_service import upsert_memory, search_memories

llm_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


# ─── Short-Term Memory ────────────────────────────────────────────────────────

async def get_short_term_memory(session_id: str) -> List[Dict]:
    """
    Retrieve the last N messages from the current session.
    These are injected directly into the LLM context window.
    """
    db = get_db()
    messages = await db.messages.find(
        {"session_id": session_id},
        {"_id": 0, "role": 1, "content": 1},
    ).sort("created_at", -1).limit(settings.SHORT_TERM_MEMORY_SIZE).to_list(None)

    # Reverse so oldest is first
    return list(reversed(messages))


# ─── Long-Term Memory (MongoDB) ───────────────────────────────────────────────

async def store_long_term_memory(
    user_id: str,
    content: str,
    memory_type: str = "fact",
    importance: float = 0.5,
) -> str:
    """
    Store an extracted fact/goal/preference in MongoDB AND Pinecone.
    Returns the memory document ID.
    """
    db = get_db()
    memory_id = str(uuid.uuid4())

    # Embed the memory content for semantic retrieval
    embedding = await get_embedding(content)

    # Save to MongoDB
    doc = {
        "_id": memory_id,
        "user_id": user_id,
        "content": content,
        "memory_type": memory_type,
        "importance": importance,
        "embedding_id": memory_id,  # same as _id for simplicity
        "created_at": datetime.utcnow(),
        "last_accessed": None,
        "access_count": 0,
    }
    await db.memories.insert_one(doc)

    # Store in Pinecone for semantic search
    await upsert_memory(
        memory_id=memory_id,
        embedding=embedding,
        metadata={
            "user_id": user_id,
            "content": content,
            "memory_type": memory_type,
            "importance": importance,
        },
    )

    return memory_id


async def get_long_term_memories(user_id: str, limit: int = 20) -> List[Dict]:
    """Retrieve most recent long-term memories for a user."""
    db = get_db()
    memories = await db.memories.find(
        {"user_id": user_id}
    ).sort("created_at", -1).limit(limit).to_list(None)
    return memories


async def retrieve_relevant_memories(
    user_id: str, query: str, top_k: int = 5
) -> List[Dict]:
    """
    Find semantically relevant memories for the current query.
    Uses Pinecone similarity search + updates access tracking in MongoDB.
    """
    query_embedding = await get_embedding(query)
    results = await search_memories(query_embedding, user_id=user_id, top_k=top_k)

    # Update access timestamps in MongoDB (non-blocking)
    if results:
        db = get_db()
        memory_ids = [r["id"] for r in results]
        await db.memories.update_many(
            {"_id": {"$in": memory_ids}},
            {
                "$set": {"last_accessed": datetime.utcnow()},
                "$inc": {"access_count": 1},
            },
        )

    return results


# ─── Memory Intelligence: Auto-extract from conversation ─────────────────────

EXTRACTION_PROMPT = """
You are a memory extraction system. Given a conversation exchange, extract any
important facts, preferences, goals, or notable information about the user that
would be useful to remember for future conversations.

Rules:
- Extract ONLY clearly stated facts (not inferences)
- Each memory should be a single, self-contained sentence
- Focus on: name, profession, location, preferences, goals, past experiences
- Return a JSON array of objects: [{"content": "...", "type": "fact|goal|preference"}]
- Return empty array [] if nothing worth remembering

Conversation:
{conversation}
"""


async def auto_extract_memories(
    user_id: str, user_message: str, assistant_response: str
) -> List[str]:
    """
    Automatically extract and store important facts from a conversation turn.
    Called asynchronously after each response to avoid latency.
    Returns list of stored memory IDs.
    """
    conversation = f"User: {user_message}\nAssistant: {assistant_response}"

    response = await llm_client.chat.completions.create(
        model="gpt-4o-mini",  # Use cheaper model for extraction
        messages=[
            {
                "role": "user",
                "content": EXTRACTION_PROMPT.format(conversation=conversation),
            }
        ],
        response_format={"type": "json_object"},
        max_tokens=500,
    )

    import json

    try:
        data = json.loads(response.choices[0].message.content)
        memories = data if isinstance(data, list) else data.get("memories", [])
    except Exception:
        return []

    stored_ids = []
    for mem in memories:
        if isinstance(mem, dict) and mem.get("content"):
            mem_id = await store_long_term_memory(
                user_id=user_id,
                content=mem["content"],
                memory_type=mem.get("type", "fact"),
                importance=0.7,
            )
            stored_ids.append(mem_id)

    return stored_ids


# ─── Session Summarization ────────────────────────────────────────────────────

async def summarize_session(session_id: str, user_id: str) -> Optional[str]:
    """
    Generate a compressed summary of a session when it gets too long.
    Stores the summary as a semantic memory.
    """
    db = get_db()
    messages = await db.messages.find(
        {"session_id": session_id},
        {"role": 1, "content": 1, "_id": 0},
    ).sort("created_at", 1).to_list(None)

    if len(messages) < 10:
        return None  # Not long enough to summarize

    conversation = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in messages
    )

    response = await llm_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "user",
                "content": f"Summarize this conversation concisely in 3-5 sentences, focusing on key topics and outcomes:\n\n{conversation}",
            }
        ],
        max_tokens=300,
    )

    summary = response.choices[0].message.content

    # Store summary as a semantic memory
    await store_long_term_memory(
        user_id=user_id,
        content=f"Past conversation summary: {summary}",
        memory_type="summary",
        importance=0.8,
    )

    # Update session in MongoDB
    await db.sessions.update_one(
        {"_id": session_id}, {"$set": {"summary": summary}}
    )

    return summary
