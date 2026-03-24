"""
Chat Router — streaming chat with RAG pipeline.
Includes full error handling and graceful fallback when services are unavailable.
"""

import uuid
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse

from app.routers.auth import get_current_user
from app.database.mongo import get_db
from app.models.chat import ChatRequest, FeedbackRequest
from app.services.rag_service import run_rag_pipeline
from app.services.memory_service import auto_extract_memories, summarize_session

router = APIRouter()


# ─── Session Management ───────────────────────────────────────────────────────

@router.post("/sessions")
async def create_session(
    title: str = "New Chat",
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    session_id = str(uuid.uuid4())
    now = datetime.utcnow()
    await db.sessions.insert_one({
        "_id": session_id,
        "user_id": current_user["sub"],
        "title": title,
        "created_at": now,
        "updated_at": now,
        "message_count": 0,
        "summary": None,
    })
    return {"session_id": session_id, "title": title, "created_at": now}


@router.get("/sessions")
async def list_sessions(current_user: dict = Depends(get_current_user)):
    db = get_db()
    sessions = await db.sessions.find(
        {"user_id": current_user["sub"]}
    ).sort("updated_at", -1).limit(50).to_list(None)
    return [
        {
            "id": s["_id"],
            "title": s.get("title", "Untitled"),
            "updated_at": s["updated_at"],
            "message_count": s.get("message_count", 0),
        }
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    session = await db.sessions.find_one(
        {"_id": session_id, "user_id": current_user["sub"]}
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    await db.sessions.delete_one({"_id": session_id})
    await db.messages.delete_many({"session_id": session_id})
    return {"message": "Session deleted"}


# ─── Main Chat Endpoint ───────────────────────────────────────────────────────

@router.post("")
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    user_id = current_user["sub"]
    username = current_user.get("username", "User")

    # Create or validate session
    session_id = request.session_id
    if not session_id:
        session_id = str(uuid.uuid4())
        title = request.message[:50] + ("..." if len(request.message) > 50 else "")
        now = datetime.utcnow()
        await db.sessions.insert_one({
            "_id": session_id,
            "user_id": user_id,
            "title": title,
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
            "summary": None,
        })
    else:
        session = await db.sessions.find_one({"_id": session_id, "user_id": user_id})
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

    # Save user message
    user_msg_id = str(uuid.uuid4())
    await db.messages.insert_one({
        "_id": user_msg_id,
        "session_id": session_id,
        "user_id": user_id,
        "role": "user",
        "content": request.message,
        "created_at": datetime.utcnow(),
        "sources": [],
        "feedback": None,
    })

    async def generate():
        full_response = ""
        sources = []
        assistant_msg_id = str(uuid.uuid4())

        try:
            # Send session_id first so frontend can track it
            yield f"data: {json.dumps({'type': 'session_id', 'session_id': session_id})}\n\n"

            # Run RAG pipeline
            stream, sources = await run_rag_pipeline(
                user_id=user_id,
                session_id=session_id,
                user_message=request.message,
                username=username,
                stream=True,
            )

            # Stream tokens to client
            async for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    full_response += delta.content
                    yield f"data: {json.dumps({'type': 'token', 'content': delta.content})}\n\n"

            # Send sources and done signal
            yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg_id})}\n\n"

        except Exception as e:
            error_msg = str(e)

            # Friendly error messages for common issues
            if "api_key" in error_msg.lower() or "authentication" in error_msg.lower() or "invalid_api_key" in error_msg.lower():
                friendly = "⚠️ OpenAI API key is missing or invalid. Please check your .env file and restart."
            elif "pinecone" in error_msg.lower() or "index" in error_msg.lower():
                friendly = "⚠️ Pinecone connection failed. Please check your PINECONE_API_KEY in .env and restart."
            elif "rate limit" in error_msg.lower() or "rate_limit" in error_msg.lower():
                friendly = "⚠️ OpenAI rate limit reached. Please wait a moment and try again."
            elif "quota" in error_msg.lower() or "billing" in error_msg.lower():
                friendly = "⚠️ OpenAI quota exceeded. Please check your billing at platform.openai.com."
            else:
                friendly = f"⚠️ Something went wrong: {error_msg}"

            full_response = friendly
            yield f"data: {json.dumps({'type': 'token', 'content': friendly})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg_id})}\n\n"

        # Always persist the assistant message (even errors)
        await db.messages.insert_one({
            "_id": assistant_msg_id,
            "session_id": session_id,
            "user_id": user_id,
            "role": "assistant",
            "content": full_response,
            "created_at": datetime.utcnow(),
            "sources": sources,
            "feedback": None,
        })

        await db.sessions.update_one(
            {"_id": session_id},
            {
                "$set": {"updated_at": datetime.utcnow()},
                "$inc": {"message_count": 2},
            },
        )

        # Background: extract memories
        if full_response and not full_response.startswith("⚠️"):
            background_tasks.add_task(
                auto_extract_memories, user_id, request.message, full_response
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ─── Feedback ─────────────────────────────────────────────────────────────────

@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    result = await db.messages.update_one(
        {"_id": request.message_id, "user_id": current_user["sub"]},
        {"$set": {"feedback": request.feedback}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"message": "Feedback recorded"}
