"""FastAPI application entry point."""

import shutil
import tempfile
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel

from app.chatbot import Chatbot
from app.config import settings
from app.knowledge_base import KnowledgeBase

app = FastAPI(
    title="AI Customer Support Chatbot",
    description="RAG-powered chatbot that answers questions from your knowledge base.",
    version="1.0.0",
)

kb = KnowledgeBase()
bot = Chatbot(kb)


# ------------------------------------------------------------------
# Request / Response models
# ------------------------------------------------------------------

class ChatRequest(BaseModel):
    question: str
    session_id: str = "default"
    top_k: int = 3


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]
    session_id: str


class UploadResponse(BaseModel):
    filename: str
    chunks_added: int
    message: str


class StatsResponse(BaseModel):
    total_chunks: int
    collection_name: str


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------

@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "AI Customer Support Chatbot"}


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
def chat(request: ChatRequest) -> ChatResponse:
    """Send a question and receive an AI-generated answer based on the knowledge base."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        result = bot.chat(
            question=request.question,
            session_id=request.session_id,
            top_k=request.top_k,
        )
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload", response_model=UploadResponse, tags=["Knowledge Base"])
async def upload_document(file: UploadFile) -> UploadResponse:
    """Upload a PDF or TXT document to the knowledge base."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".pdf", ".txt"):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported.")

    # Save to a temp file, then ingest
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        count = kb.add_document(tmp_path, source_name=file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    return UploadResponse(
        filename=file.filename or "unknown",
        chunks_added=count,
        message=f"Successfully added {count} chunks to the knowledge base.",
    )


@app.get("/history/{session_id}", tags=["Chat"])
def get_history(session_id: str) -> list[dict]:
    """Retrieve conversation history for a session."""
    return bot.get_history(session_id)


@app.delete("/history/{session_id}", tags=["Chat"])
def clear_history(session_id: str) -> dict:
    """Clear conversation history for a session."""
    bot.clear_history(session_id)
    return {"message": f"History cleared for session '{session_id}'."}


@app.get("/knowledge-base/stats", response_model=StatsResponse, tags=["Knowledge Base"])
def knowledge_base_stats() -> StatsResponse:
    """Get knowledge base statistics."""
    return StatsResponse(**kb.get_stats())


@app.delete("/knowledge-base", tags=["Knowledge Base"])
def clear_knowledge_base() -> dict:
    """Delete all documents from the knowledge base."""
    kb.clear()
    return {"message": "Knowledge base cleared."}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
