"""RAG question-answering and chat history routes."""

from typing import List

from fastapi import APIRouter

from app.models.schemas import ChatAskRequest, ChatMessageOut
from app.services.rag_service import (
    ask_question,
    clear_chat_history,
    get_chat_history,
)

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/ask", response_model=ChatMessageOut)
def ask_rag_question(payload: ChatAskRequest):
    return ask_question(question=payload.question, top_k=payload.top_k)


@router.get("/history", response_model=List[ChatMessageOut])
def fetch_chat_history():
    return get_chat_history()


@router.delete("/history")
def delete_chat_history():
    deleted = clear_chat_history()
    return {"status": "cleared", "deleted_count": deleted}
