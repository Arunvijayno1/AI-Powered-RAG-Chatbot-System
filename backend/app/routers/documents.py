"""
Documents Router
Upload and manage knowledge base documents.
Supports: .txt, .md, .pdf
"""

import uuid
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from app.routers.auth import get_current_user
from app.database.mongo import get_db
from app.services.embedding_service import get_embeddings_batch
from app.services.pinecone_service import upsert_document_chunks, delete_vectors
from app.services.rag_service import chunk_text

router = APIRouter()

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}


def extract_text_from_pdf(content: bytes) -> str:
    """Extract plain text from a PDF file using pypdf."""
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(content))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="pypdf not installed. Add 'pypdf' to requirements.txt."
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse PDF: {str(e)}")


def get_file_extension(filename: str) -> str:
    import os
    return os.path.splitext(filename)[1].lower()


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload a document (.txt, .md, .pdf) to the knowledge base.
    Steps: read → extract text → chunk → embed → upsert to Pinecone → save to MongoDB.
    """
    ext = get_file_extension(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: .txt, .md, .pdf"
        )

    content = await file.read()

    # Extract text based on file type
    if ext == ".pdf":
        text = extract_text_from_pdf(content)
    else:
        text = content.decode("utf-8", errors="ignore")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Document is empty or could not be read")

    # Chunk the text
    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(status_code=400, detail="Could not chunk document")

    doc_id = str(uuid.uuid4())

    # Batch embed all chunks
    try:
        embeddings = await get_embeddings_batch(chunks)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding failed: {str(e)}")

    # Build Pinecone vectors
    vectors = [
        {
            "id": f"{doc_id}_chunk_{i}",
            "embedding": embeddings[i],
            "metadata": {
                "text": chunk,
                "source": file.filename,
                "document_id": doc_id,
                "chunk_index": i,
                "user_id": current_user["sub"],
            },
        }
        for i, chunk in enumerate(chunks)
    ]

    # Upsert to Pinecone
    try:
        count = await upsert_document_chunks(vectors, namespace="documents")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vector DB upsert failed: {str(e)}")

    # Save metadata to MongoDB
    db = get_db()
    await db.documents.insert_one({
        "_id": doc_id,
        "user_id": current_user["sub"],
        "filename": file.filename,
        "file_type": ext,
        "chunk_count": len(chunks),
        "vector_ids": [v["id"] for v in vectors],
        "uploaded_at": datetime.utcnow(),
        "char_count": len(text),
    })

    return {
        "document_id": doc_id,
        "filename": file.filename,
        "file_type": ext,
        "chunks_created": count,
        "char_count": len(text),
        "message": "Document uploaded and indexed successfully",
    }


@router.get("/list")
async def list_documents(current_user: dict = Depends(get_current_user)):
    """List all uploaded documents for the current user."""
    db = get_db()
    docs = await db.documents.find(
        {"user_id": current_user["sub"]},
        {"_id": 1, "filename": 1, "file_type": 1, "chunk_count": 1, "uploaded_at": 1, "char_count": 1},
    ).sort("uploaded_at", -1).to_list(None)

    return [
        {
            "id": str(d["_id"]),
            "filename": d["filename"],
            "file_type": d.get("file_type", ".txt"),
            "chunk_count": d["chunk_count"],
            "uploaded_at": d["uploaded_at"],
            "char_count": d.get("char_count", 0),
        }
        for d in docs
    ]


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a document and its vectors from Pinecone."""
    db = get_db()
    doc = await db.documents.find_one(
        {"_id": document_id, "user_id": current_user["sub"]}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    await delete_vectors(doc.get("vector_ids", []), namespace="documents")
    await db.documents.delete_one({"_id": document_id})

    return {"message": f"Document '{doc['filename']}' deleted"}
