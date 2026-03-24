"""
Pinecone Vector Database Service
Handles upsert, query, and delete operations for semantic search.
Namespaces: "documents" (knowledge base) and "memory" (user memory).
"""

from typing import List, Dict, Optional, Tuple
from pinecone import Pinecone, ServerlessSpec  # pip install pinecone
from app.config import settings

# Initialize Pinecone client
pc = Pinecone(api_key=settings.PINECONE_API_KEY)


def get_index():
    """Get or create the Pinecone index."""
    existing = [i.name for i in pc.list_indexes()]
    if settings.PINECONE_INDEX_NAME not in existing:
        pc.create_index(
            name=settings.PINECONE_INDEX_NAME,
            dimension=settings.EMBEDDING_DIMENSIONS,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return pc.Index(settings.PINECONE_INDEX_NAME)


# ─── Document namespace ───────────────────────────────────────────────────────

async def upsert_document_chunks(
    chunks: List[Dict],  # [{"id": str, "embedding": List[float], "metadata": dict}]
    namespace: str = "documents",
) -> int:
    """
    Store document chunks in Pinecone.
    Metadata should include: text, source, chunk_index, user_id.
    Returns number of vectors upserted.
    """
    index = get_index()
    vectors = [
        {
            "id": chunk["id"],
            "values": chunk["embedding"],
            "metadata": chunk["metadata"],
        }
        for chunk in chunks
    ]
    # Batch upserts in groups of 100 (Pinecone limit)
    for i in range(0, len(vectors), 100):
        batch = vectors[i : i + 100]
        index.upsert(vectors=batch, namespace=namespace)

    return len(vectors)


async def search_documents(
    query_embedding: List[float],
    top_k: int = 5,
    namespace: str = "documents",
    filter: Optional[Dict] = None,
) -> List[Dict]:
    """
    Query Pinecone for the most relevant document chunks.
    Returns a list of matches with score and metadata.
    """
    index = get_index()
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        namespace=namespace,
        filter=filter,
    )
    return [
        {
            "id": match.id,
            "score": match.score,
            "text": match.metadata.get("text", ""),
            "source": match.metadata.get("source", "Unknown"),
            "chunk_index": match.metadata.get("chunk_index", 0),
        }
        for match in results.matches
    ]


# ─── Memory namespace ─────────────────────────────────────────────────────────

async def upsert_memory(
    memory_id: str,
    embedding: List[float],
    metadata: Dict,
    namespace: str = "memory",
) -> None:
    """Store a memory vector."""
    index = get_index()
    index.upsert(
        vectors=[{"id": memory_id, "values": embedding, "metadata": metadata}],
        namespace=namespace,
    )


async def search_memories(
    query_embedding: List[float],
    user_id: str,
    top_k: int = 5,
    namespace: str = "memory",
) -> List[Dict]:
    """
    Search user's semantic memories using vector similarity.
    Filtered by user_id for data isolation.
    """
    index = get_index()
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        namespace=namespace,
        filter={"user_id": {"$eq": user_id}},
    )
    return [
        {
            "id": match.id,
            "score": match.score,
            "content": match.metadata.get("content", ""),
            "memory_type": match.metadata.get("memory_type", "fact"),
            "importance": match.metadata.get("importance", 0.5),
        }
        for match in results.matches
    ]


async def delete_vectors(ids: List[str], namespace: str = "documents") -> None:
    """Delete vectors by ID."""
    index = get_index()
    index.delete(ids=ids, namespace=namespace)
