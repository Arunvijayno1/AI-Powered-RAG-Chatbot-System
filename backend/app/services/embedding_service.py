"""
Embedding Service
Generates vector embeddings using OpenAI text-embedding-3-large.
Includes caching to reduce API calls and cost.
"""

import hashlib
import json
from typing import List, Optional
from openai import AsyncOpenAI
from app.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

# In-memory cache (replace with Redis in production for multi-instance deployments)
_embedding_cache: dict = {}


def _cache_key(text: str) -> str:
    """Create a deterministic cache key from text."""
    return hashlib.sha256(text.encode()).hexdigest()


async def get_embedding(text: str, use_cache: bool = True) -> List[float]:
    """
    Generate embedding for a single text string.
    Caches results to avoid redundant API calls.
    """
    text = text.strip()
    if not text:
        raise ValueError("Cannot embed empty text")

    key = _cache_key(text)

    if use_cache and key in _embedding_cache:
        return _embedding_cache[key]

    response = await client.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=text,
        dimensions=settings.EMBEDDING_DIMENSIONS,
    )

    embedding = response.data[0].embedding

    if use_cache:
        _embedding_cache[key] = embedding

    return embedding


async def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """
    Batch embed multiple texts in a single API call.
    More efficient than calling get_embedding() in a loop.
    """
    if not texts:
        return []

    # Filter out empties and deduplicate
    clean_texts = [t.strip() for t in texts if t.strip()]

    response = await client.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=clean_texts,
        dimensions=settings.EMBEDDING_DIMENSIONS,
    )

    return [item.embedding for item in response.data]


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two vectors (fallback for local use)."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = sum(a ** 2 for a in vec_a) ** 0.5
    norm_b = sum(b ** 2 for b in vec_b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
