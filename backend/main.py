"""
main.py — FastAPI Backend for DocuQuery AI
==========================================
A thin API wrapper around the existing RAG pipeline.
Core logic in core/ is completely untouched.
"""

import os
import sys
import tempfile
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ─── Ensure the backend directory is on sys.path ───
# This allows `core/config.py` to import from sibling modules
BACKEND_DIR = Path(__file__).resolve().parent
CORE_DIR = BACKEND_DIR / "core"
sys.path.insert(0, str(CORE_DIR))

from core.rag_pipeline import RAGPipeline

# ─── Logging ───
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("docuquery-api")

# ─── FastAPI App ───
app = FastAPI(
    title="DocuQuery AI API",
    description="RAG-powered document Q&A backend",
    version="1.0.0",
)

# ─── CORS — allow the Next.js frontend in dev ───
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"  # Allow Vercel deployments
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Pydantic Models ───
class AskRequest(BaseModel):
    question: str
    top_k: int = 5

class ConfigureRequest(BaseModel):
    api_key: str

# ─── Global Pipeline State ───
pipeline: Optional[RAGPipeline] = None


def get_pipeline() -> RAGPipeline:
    """Lazy-initialize the RAG pipeline."""
    global pipeline
    if pipeline is None:
        api_key = os.environ.get("GROQ_API_KEY", "")
        if not api_key:
            raise HTTPException(
                status_code=400,
                detail="GROQ_API_KEY not configured. Send a POST to /api/configure first.",
            )
        pipeline = RAGPipeline(api_key=api_key)
    return pipeline


# ─────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────

@app.get("/api/health")
async def health():
    """Health check + pipeline status."""
    has_key = bool(os.environ.get("GROQ_API_KEY"))
    is_ready = pipeline is not None
    is_indexed = pipeline.is_indexed if is_ready else False
    return {
        "status": "ok",
        "api_key_configured": has_key,
        "pipeline_ready": is_ready,
        "document_indexed": is_indexed,
    }


@app.post("/api/configure")
async def configure(req: ConfigureRequest):
    """Set the Groq API key at runtime (from the frontend UI)."""
    global pipeline
    os.environ["GROQ_API_KEY"] = req.api_key
    # Re-initialize pipeline with the new key
    try:
        pipeline = RAGPipeline(api_key=req.api_key)
        return {"status": "configured", "message": "API key set and pipeline initialized."}
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload a document and index it for Q&A."""
    pipe = get_pipeline()

    # Validate file type
    allowed_extensions = {".pdf", ".docx", ".txt"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {suffix}. Use {', '.join(allowed_extensions)}",
        )

    # Save to temp file, then index
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        result = pipe.index_document(tmp_path, force_reindex=True)
        return {
            "status": result["status"],
            "chunks": result["chunks"],
            "filename": file.filename,
        }
    except Exception as e:
        logger.error(f"Upload/index failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


@app.post("/api/ask")
async def ask_question(req: AskRequest):
    """Ask a question about the indexed document."""
    pipe = get_pipeline()

    if not pipe.is_indexed:
        raise HTTPException(
            status_code=400,
            detail="No document indexed yet. Upload a document first.",
        )

    try:
        result = pipe.ask(req.question, top_k=req.top_k)
        return result
    except Exception as e:
        logger.error(f"Ask failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stats")
async def get_stats():
    """Return pipeline statistics."""
    if pipeline is None or not pipeline.is_indexed:
        return {"indexed": False}
    return pipeline.stats
