
#!/usr/bin/env python3
"""
Open Source Mentor Bot - Backend API Server
Integrates with LiteMAAS for LLM inference and handles document vectorization
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime
import asyncio

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import httpx
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Open Source Mentor Bot API",
    description="Backend for the Open Source Mentor Bot hackathon project",
    version="1.0.0"
)

# CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/tmp/mentor_bot_uploads"))
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)

LITEMAAS_BASE_URL = os.getenv("LITEMAAS_BASE_URL", "http://litemaas:8000")
LITEMAAS_API_KEY = os.getenv("LITEMAAS_API_KEY", "dev-key")
LITEMAAS_MODEL = os.getenv("LITEMAAS_MODEL", "Llama-4-Scout-17B")

# Find the parent directory (where Frontend files are)
BASE_DIR = Path(__file__).parent.parent
FRONTEND_DIR = BASE_DIR / "Frontend"

logger.info(f"BASE_DIR: {BASE_DIR}")
logger.info(f"FRONTEND_DIR: {FRONTEND_DIR}")

# In-memory storage (in production, use a database)
uploaded_files = {}
documents_db = []


# ==================== Health Check ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Open Source Mentor Bot API"
    }


@app.get("/api/stats")
async def get_stats():
    """Get vectorization statistics"""
    total_chunks = sum(len(doc.get("chunks", [])) for doc in documents_db)

    return {
        "files_uploaded": len(uploaded_files),
        "documents_processed": len(documents_db),
        "total_chunks": total_chunks,
        "storage_path": str(UPLOAD_DIR),
        "timestamp": datetime.utcnow().isoformat()
    }


# ==================== File Upload & Vectorization ====================

@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    Upload and vectorize a file
    Supported formats: PDF, TXT, MD, DOCX
    """
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        # Check file extension
        ext = Path(file.filename).suffix.lower()
        supported_exts = {".pdf", ".txt", ".md", ".docx"}
        if ext not in supported_exts:
            raise HTTPException(
                status_code=400,
                detail=f"File type {ext} not supported. Use: {supported_exts}"
            )

        # Read file content
        contents = await file.read()
        if len(contents) > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(status_code=413, detail="File too large (max 10MB)")

        # Generate file ID
        file_id = f"{datetime.utcnow().timestamp()}_{file.filename}"
        file_path = UPLOAD_DIR / file_id

        # Save file
        with open(file_path, "wb") as f:
            f.write(contents)

        # Process file in background
        background_tasks.add_task(
            process_file_vectorization,
            file_id,
            str(file_path),
            file.filename,
            ext
        )

        # Track file
        uploaded_files[file_id] = {
            "id": file_id,
            "filename": file.filename,
            "size": len(contents),
            "type": ext,
            "status": "processing",
            "uploaded_at": datetime.utcnow().isoformat()
        }

        logger.info(f"File uploaded: {file_id} ({file.filename})")

        return {
            "file_id": file_id,
            "filename": file.filename,
            "status": "processing",
            "message": "File uploaded and queued for vectorization"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/files/{file_id}")
async def get_file_status(file_id: str):
    """Get status of an uploaded file"""
    if file_id not in uploaded_files:
        raise HTTPException(status_code=404, detail="File not found")

    file_info = uploaded_files[file_id]

    # Find associated documents
    docs = [d for d in documents_db if d.get("file_id") == file_id]

    return {
        **file_info,
        "documents_created": len(docs),
        "total_chunks": sum(len(d.get("chunks", [])) for d in docs)
    }


@app.delete("/api/files/{file_id}")
async def delete_file(file_id: str):
    """Delete an uploaded file and its vectorized data"""
    if file_id not in uploaded_files:
        raise HTTPException(status_code=404, detail="File not found")

    # Remove from database
    global documents_db
    documents_db = [d for d in documents_db if d.get("file_id") != file_id]

    # Remove file
    file_path = UPLOAD_DIR / file_id
    if file_path.exists():
        file_path.unlink()

    # Remove from tracking
    del uploaded_files[file_id]

    logger.info(f"File deleted: {file_id}")

    return {"message": "File deleted successfully", "file_id": file_id}


# ==================== Vectorization ====================

async def process_file_vectorization(
    file_id: str,
    file_path: str,
    filename: str,
    ext: str
):
    """Process file and create embeddings"""
    try:
        # Extract text content
        content = await extract_text_content(file_path, ext)

        if not content:
            raise ValueError("Could not extract text from file")

        # Create chunks and embeddings
        chunks = create_text_chunks(content, chunk_size=512, overlap=50)
        embeddings = []

        for i, chunk in enumerate(chunks):
            embedding = await generate_embedding(chunk["text"])
            embeddings.append({
                "id": f"{file_id}_chunk_{i}",
                "index": i,
                "text": chunk["text"],
                "vector": embedding,
                "metadata": {"file_id": file_id, "chunk_index": i}
            })

        # Store in database
        document = {
            "file_id": file_id,
            "filename": filename,
            "content": content[:1000],
            "chunks": embeddings,
            "created_at": datetime.utcnow().isoformat()
        }
        documents_db.append(document)

        # Update file status
        uploaded_files[file_id]["status"] = "complete"
        uploaded_files[file_id]["chunks_created"] = len(embeddings)

        logger.info(f"Vectorization complete: {file_id} ({len(embeddings)} chunks)")

    except Exception as e:
        logger.error(f"Vectorization error for {file_id}: {str(e)}")
        uploaded_files[file_id]["status"] = "error"
        uploaded_files[file_id]["error"] = str(e)


async def extract_text_content(file_path: str, ext: str) -> Optional[str]:
    """Extract text content from file"""
    try:
        if ext == ".txt" or ext == ".md":
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()

        elif ext == ".pdf":
            logger.warning("PDF extraction requires additional library")
            with open(file_path, "rb") as f:
                return f"PDF file with {len(f.read())} bytes. Install pdfplumber for full extraction."

        elif ext == ".docx":
            logger.warning("DOCX extraction requires python-docx library")
            return "DOCX extraction requires additional library. Please convert to PDF or TXT."

        else:
            return None

    except Exception as e:
        logger.error(f"Text extraction error: {str(e)}")
        return None


def create_text_chunks(
    text: str,
    chunk_size: int = 512,
    overlap: int = 50
) -> List[Dict[str, str]]:
    """Split text into overlapping chunks"""
    chunks = []

    sentences = text.replace("\n", " ").split(". ")

    current_chunk = ""
    chunk_index = 0

    for sentence in sentences:
        test_chunk = current_chunk + sentence + ". "

        if len(test_chunk) > chunk_size and current_chunk:
            chunks.append({
                "index": chunk_index,
                "text": current_chunk.strip()
            })
            chunk_index += 1

            overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
            current_chunk = overlap_text + " " + sentence + ". "
        else:
            current_chunk = test_chunk

    if current_chunk.strip():
        chunks.append({
            "index": chunk_index,
            "text": current_chunk.strip()
        })

    return chunks


async def generate_embedding(text: str) -> List[float]:
    """Generate embeddings for text"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{LITEMAAS_BASE_URL}/v1/embeddings",
                json={
                    "input": text,
                    "model": "text-embedding-3-small"
                },
                headers={"Authorization": f"Bearer {LITEMAAS_API_KEY}"},
                timeout=10.0
            )
            if response.status_code == 200:
                data = response.json()
                return data["data"][0]["embedding"]
    except Exception as e:
        logger.warning(f"Could not call embedding API: {str(e)}")

    # Fallback
    import hashlib
    hash_obj = hashlib.sha256(text.encode())
    hash_int = int(hash_obj.hexdigest(), 16)

    embedding = []
    for i in range(384):
        seed = (hash_int + i) % 1000
        value = (seed % 100 - 50) / 50.0
        embedding.append(value)

    return embedding


# ==================== Query & Retrieval ====================

@app.post("/api/query")
async def query_documents(request: dict):
    """Query the knowledge base and get response from LiteMAAS"""
    try:
        query = request.get("query", "").strip()

        if not query:
            raise HTTPException(status_code=400, detail="Query required")

        if not documents_db:
            return {
                "response": "No documents available. Please upload some files first.",
                "sources": []
            }

        relevant_chunks = find_relevant_chunks(query, top_k=3)
        enhanced_context = build_context(query, relevant_chunks)
        response = await call_litemaas(query, enhanced_context)

        return {
            "response": response,
            "sources": [{"text": chunk["text"][:200], "file": chunk.get("file_id")} 
                       for chunk in relevant_chunks],
            "model": LITEMAAS_MODEL
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Query error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def find_relevant_chunks(query: str, top_k: int = 3) -> List[Dict]:
    """Find most relevant chunks using simple text matching"""
    scored = []
    query_lower = query.lower()

    for doc in documents_db:
        for chunk in doc.get("chunks", []):
            score = calculate_similarity(query_lower, chunk["text"].lower())
            if score > 0:
                scored.append({
                    **chunk,
                    "score": score,
                    "file_id": doc.get("file_id"),
                    "filename": doc.get("filename")
                })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]


def calculate_similarity(query: str, text: str) -> float:
    """Simple BM25-like relevance scoring"""
    query_words = set(query.split())
    text_words = set(text.split())

    matches = len(query_words & text_words)
    return matches / max(len(query_words), 1)


def build_context(query: str, relevant_chunks: List[Dict]) -> str:
    """Build context string from relevant chunks"""
    context = f"User Query: {query}\n\nRelevant Documentation:\n\n"

    for i, chunk in enumerate(relevant_chunks, 1):
        context += f"[Source {i} from {chunk.get('filename')}]:\n"
        context += chunk["text"][:300] + "...\n\n"

    return context


async def call_litemaas(query: str, context: str) -> str:
    """Call LiteMAAS API for inference"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{LITEMAAS_BASE_URL}/v1/chat/completions",
                json={
                    "model": LITEMAAS_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are an Open Source Mentor Bot helping beginners learn about open source collaboration and Red Hat values."
                        },
                        {
                            "role": "user",
                            "content": context
                        }
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500
                },
                headers={"Authorization": f"Bearer {LITEMAAS_API_KEY}"}
            )

            if response.status_code == 200:
                data = response.json()
                return data["choices"][0]["message"]["content"]
            else:
                logger.warning(f"LiteMAAS API error: {response.status_code}")
                return generate_local_response(query)

    except Exception as e:
        logger.warning(f"LiteMAAS API call failed: {str(e)}")
        return generate_local_response(query)


def generate_local_response(query: str) -> str:
    """Generate response locally if API unavailable"""
    query_lower = query.lower()

    responses = {
        "open source": "Open source software has publicly available source code that anyone can inspect, modify, and share.",
        "red hat": "Red Hat is committed to open collaboration, transparency, and community-first principles.",
        "contribute": "To contribute to open source projects: 1) Read the CONTRIBUTING.md file, 2) Start with good first issues, 3) Fork the repository, 4) Make changes, 5) Submit a pull request.",
        "collaboration": "Effective open source collaboration requires clear communication, well-documented decisions, respectful code review."
    }

    for keyword, response in responses.items():
        if keyword in query_lower:
            return response

    return "I can help with questions about open source, Red Hat values, and collaboration."


# ==================== Serve Frontend ====================

@app.get("/")
async def serve_index():
    """Serve the main HTML page"""
    index_path = FRONTEND_DIR / "index.html"
    logger.info(f"Trying to serve: {index_path}")

    if index_path.exists():
        return FileResponse(index_path)

    logger.warning(f"index.html not found at {index_path}")
    return {"message": "Open Source Mentor Bot API - HTML not found"}


@app.get("/app.js")
async def serve_app_js():
    """Serve app.js"""
    app_js_path = FRONTEND_DIR / "app.js"
    if app_js_path.exists():
        return FileResponse(app_js_path)
    return JSONResponse({"error": "app.js not found"}, status_code=404)


@app.get("/styles.css")
async def serve_styles():
    """Serve styles.css"""
    styles_path = FRONTEND_DIR / "styles.css"
    if styles_path.exists():
        return FileResponse(styles_path, media_type="text/css")
    return JSONResponse({"error": "styles.css not found"}, status_code=404)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))

    logger.info(f"Starting Mentor Bot API on port {port}")
    logger.info(f"Frontend directory: {FRONTEND_DIR}")
    logger.info(f"LiteMAAS URL: {LITEMAAS_BASE_URL}")
    logger.info(f"Model: {LITEMAAS_MODEL}")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )