"""FastAPI application entry point."""

import logging
import shutil
import tempfile
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.chatbot import Chatbot
from app.config import settings
from app.knowledge_base import KnowledgeBase

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Customer Support Chatbot",
    description="RAG-powered chatbot that answers questions from your knowledge base. "
    "Supports Lark (飞书) and WeChat Work (企业微信) integrations for China deployment.",
    version="2.0.0",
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
# Core endpoints
# ------------------------------------------------------------------

@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "AI Customer Support Chatbot",
        "llm_provider": settings.LLM_PROVIDER,
    }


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


# ==================================================================
# Lark / Feishu (飞书) webhook
# ==================================================================

@app.post("/webhook/lark", tags=["Lark"])
async def lark_webhook(request: Request) -> dict:
    """Receive messages from Lark / Feishu bot.

    Handles the url_verification challenge and im.message.receive_v1 events.
    """
    body = await request.json()

    # Handle Lark URL verification challenge
    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge", "")}

    from app.integrations.lark_bot import lark_bot

    parsed = lark_bot.parse_event(body)
    if parsed is None:
        return {"code": 0, "msg": "ignored"}

    # Use sender's open_id as session id for conversation continuity
    session_id = f"lark_{parsed['sender_id']}"
    result = bot.chat(question=parsed["text"], session_id=session_id)

    # Reply in the same conversation
    lark_bot.reply(parsed["message_id"], result["answer"])

    return {"code": 0, "msg": "ok"}


# ==================================================================
# WeChat Work (企业微信) webhook
# ==================================================================

@app.get("/webhook/wechat", tags=["WeChat Work"])
def wechat_verify(
    msg_signature: str = Query(...),
    timestamp: str = Query(...),
    nonce: str = Query(...),
    echostr: str = Query(...),
) -> PlainTextResponse:
    """WeChat Work callback URL verification (GET).

    WeChat sends a GET request on first setup to verify ownership.
    """
    from app.integrations.wechat_bot import wechat_bot

    if wechat_bot.verify_signature(settings.WECHAT_TOKEN, timestamp, nonce, msg_signature):
        return PlainTextResponse(echostr)
    raise HTTPException(status_code=403, detail="Invalid signature")


@app.post("/webhook/wechat", tags=["WeChat Work"])
async def wechat_webhook(request: Request) -> PlainTextResponse:
    """Receive messages from WeChat Work.

    Note: In production, the XML body should be decrypted first if
    EncodingAESKey is configured. This example handles plaintext mode.
    """
    xml_body = (await request.body()).decode("utf-8")

    from app.integrations.wechat_bot import wechat_bot

    parsed = wechat_bot.parse_xml_message(xml_body)
    if parsed is None:
        return PlainTextResponse("success")

    session_id = f"wechat_{parsed['from_user']}"
    result = bot.chat(question=parsed["content"], session_id=session_id)

    # Send reply asynchronously via WeChat Work API
    wechat_bot.send_text(parsed["from_user"], result["answer"])

    return PlainTextResponse("success")


if __name__ == "__main__":
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
