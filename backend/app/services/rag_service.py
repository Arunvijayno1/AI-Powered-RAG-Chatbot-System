"""
RAG Pipeline Service
Core pipeline: Query → Embed → Retrieve → Inject Context → LLM → Response

Pipeline Flow:
  1. Embed user query
  2. Search Pinecone for relevant document chunks
  3. Retrieve relevant semantic memories
  4. Build dynamic prompt with injected context
  5. Stream response from GPT-4o
"""

import tiktoken
from typing import List, Dict, AsyncGenerator, Tuple
from openai import AsyncOpenAI

from app.config import settings
from app.services.embedding_service import get_embedding
from app.services.pinecone_service import search_documents
from app.services.memory_service import retrieve_relevant_memories, get_short_term_memory

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
tokenizer = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """Count tokens in a string."""
    return len(tokenizer.encode(text))


def truncate_to_token_limit(text: str, max_tokens: int) -> str:
    """Truncate text to fit within token limit."""
    tokens = tokenizer.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return tokenizer.decode(tokens[:max_tokens]) + "..."


# ─── Prompt Construction ──────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an intelligent AI assistant with memory and access to a knowledge base.

Your capabilities:
- You remember past conversations and user preferences
- You retrieve relevant information from your knowledge base
- You combine retrieved context with your own reasoning to give accurate answers
- You ALWAYS cite your sources when using retrieved information

Instructions:
- If the retrieved context contains the answer, use it and cite the source
- If you're uncertain or the information isn't in context, say "I don't have specific information about that" — never hallucinate
- Keep responses concise, helpful, and friendly
- Use markdown formatting for clarity when appropriate

Current date: {current_date}
User: {username}"""

CONTEXT_TEMPLATE = """
---
## Retrieved Knowledge Base Context
{documents}

## Relevant Past Memories
{memories}

---
"""


def build_prompt(
    user_message: str,
    document_context: List[Dict],
    memory_context: List[Dict],
    conversation_history: List[Dict],
    username: str = "User",
) -> List[Dict]:
    """
    Build the full message array for the LLM, including:
    - System prompt with identity + instructions
    - Injected document context and memories
    - Short-term conversation history
    - Current user message
    """
    from datetime import datetime

    system_content = SYSTEM_PROMPT.format(
        current_date=datetime.utcnow().strftime("%Y-%m-%d"),
        username=username,
    )

    # Format document context
    if document_context:
        doc_text = "\n\n".join(
            f"[Source: {d['source']}]\n{d['text']}" for d in document_context
        )
    else:
        doc_text = "No relevant documents found in knowledge base."

    # Format memory context
    if memory_context:
        mem_text = "\n".join(
            f"- [{m['memory_type']}] {m['content']}" for m in memory_context
        )
    else:
        mem_text = "No relevant past memories found."

    context_block = CONTEXT_TEMPLATE.format(
        documents=doc_text,
        memories=mem_text,
    )

    messages = [
        {"role": "system", "content": system_content + "\n" + context_block},
    ]

    # Add short-term conversation history
    for msg in conversation_history:
        messages.append({"role": msg["role"], "content": msg["content"]})

    # Add current user message
    messages.append({"role": "user", "content": user_message})

    return messages


# ─── Main RAG Pipeline ────────────────────────────────────────────────────────

async def run_rag_pipeline(
    user_id: str,
    session_id: str,
    user_message: str,
    username: str = "User",
    stream: bool = True,
) -> Tuple[AsyncGenerator, List[Dict]]:
    """
    Execute the full RAG pipeline.
    Returns (stream_generator, source_documents).
    """
    # Step 1: Embed the query
    query_embedding = await get_embedding(user_message)

    # Step 2: Retrieve relevant documents from Pinecone (knowledge base)
    document_results = await search_documents(
        query_embedding=query_embedding,
        top_k=settings.TOP_K_RESULTS,
        namespace="documents",
        filter=None,  # Can filter by user_id for private docs
    )

    # Step 3: Retrieve relevant semantic memories
    memory_results = await retrieve_relevant_memories(
        user_id=user_id,
        query=user_message,
        top_k=3,
    )

    # Step 4: Get short-term conversation history
    history = await get_short_term_memory(session_id)

    # Step 5: Build dynamic prompt
    messages = build_prompt(
        user_message=user_message,
        document_context=document_results,
        memory_context=memory_results,
        conversation_history=history,
        username=username,
    )

    # Step 6: Call LLM (streaming)
    if stream:
        generator = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            stream=True,
            max_tokens=2048,
            temperature=0.7,
        )
        return generator, document_results
    else:
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            max_tokens=2048,
            temperature=0.7,
        )
        return response.choices[0].message.content, document_results


# ─── Document Chunking (for ingestion) ───────────────────────────────────────

def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    Split text into overlapping chunks for embedding.
    Uses token-aware chunking to respect model limits.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    tokens = tokenizer.encode(text)
    chunks = []

    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunk_text = tokenizer.decode(chunk_tokens)
        chunks.append(chunk_text)
        start += chunk_size - overlap  # Slide with overlap

    return chunks
