"""RAG question-answering and chat history service."""

import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List

from fastapi import HTTPException

from app.config import get_settings
from app.database.db import db_session
from app.models.schemas import ChatMessageOut, SourceCitation
from app.rag.embeddings import embed_query
from app.rag.llm import (
    NOT_FOUND_MESSAGE,
    LLMAuthenticationError,
    LLMGenerationError,
    LLMNotConfiguredError,
    generate_rag_answer,
)
from app.rag.vector_store import get_vector_store


def _parse_sources(raw_json: str) -> List[SourceCitation]:
    try:
        items = json.loads(raw_json or "[]")
        return [SourceCitation(**item) for item in items]
    except Exception:
        return []


def _row_to_chat(row) -> ChatMessageOut:
    return ChatMessageOut(
        id=row["id"],
        user_question=row["user_question"],
        ai_answer=row["ai_answer"],
        sources=_parse_sources(row["source_document"]),
        timestamp=row["timestamp"],
    )


def get_chat_history(limit: int = 100) -> List[ChatMessageOut]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_history ORDER BY timestamp ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [_row_to_chat(r) for r in rows]


def clear_chat_history() -> int:
    with db_session() as conn:
        cur = conn.execute("DELETE FROM chat_history")
        return cur.rowcount


def ask_question(question: str, top_k: int = 5) -> ChatMessageOut:
    cleaned_question = question.strip()
    if not cleaned_question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    settings = get_settings()
    if not settings.is_llm_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Gemini API key is not configured. Please set GEMINI_API_KEY in backend/.env "
                "and restart the backend server."
            ),
        )

    # Fetch recent chat history for follow-up context
    with db_session() as conn:
        hist_rows = conn.execute(
            "SELECT user_question, ai_answer FROM chat_history ORDER BY timestamp DESC LIMIT 4"
        ).fetchall()
    recent_history = [
        {"user_question": r["user_question"], "ai_answer": r["ai_answer"]}
        for r in reversed(hist_rows)
    ]

    # Embed query & search FAISS
    vector_store = get_vector_store()
    retrieved_chunks: List[Dict] = []

    if vector_store.total_vectors > 0:
        q_emb = embed_query(cleaned_question)
        matches = vector_store.search(q_emb, top_k=top_k)

        if matches:
            emb_ids = [m[0] for m in matches]
            score_map = {m[0]: m[1] for m in matches}
            placeholders = ",".join("?" for _ in emb_ids)

            with db_session() as conn:
                rows = conn.execute(
                    f"""
                    SELECT dc.chunk_text, dc.page_number, dc.embedding_ref,
                           d.id AS document_id, d.name AS document_name
                    FROM document_chunks dc
                    JOIN documents d ON d.id = dc.document_id
                    WHERE dc.embedding_ref IN ({placeholders})
                      AND d.processing_status = 'completed'
                    """,
                    tuple(emb_ids),
                ).fetchall()

            row_by_emb = {int(r["embedding_ref"]): r for r in rows}
            for emb_id in emb_ids:
                row = row_by_emb.get(emb_id)
                if row:
                    retrieved_chunks.append(
                        {
                            "document_id": row["document_id"],
                            "document_name": row["document_name"],
                            "page_number": int(row["page_number"]),
                            "chunk_text": row["chunk_text"],
                            "score": score_map[emb_id],
                        }
                    )

    # Generate answer
    try:
        ai_answer = generate_rag_answer(
            question=cleaned_question,
            retrieved_chunks=retrieved_chunks,
            recent_history=recent_history,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LLMAuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except LLMGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Build deduplicated source citations unless answer states not found
    sources: List[SourceCitation] = []
    if NOT_FOUND_MESSAGE.lower() not in ai_answer.lower():
        seen_keys = set()
        for chunk in retrieved_chunks:
            key = (chunk["document_id"], chunk["page_number"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            snippet = chunk["chunk_text"][:240].strip()
            if len(chunk["chunk_text"]) > 240:
                snippet += "..."
            sources.append(
                SourceCitation(
                    document_id=chunk["document_id"],
                    document_name=chunk["document_name"],
                    page_number=chunk["page_number"],
                    snippet=snippet,
                    score=round(chunk["score"], 4),
                )
            )

    chat_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    sources_json = json.dumps([s.model_dump() for s in sources])

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO chat_history (id, user_question, ai_answer, source_document, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (chat_id, cleaned_question, ai_answer, sources_json, timestamp),
        )

    return ChatMessageOut(
        id=chat_id,
        user_question=cleaned_question,
        ai_answer=ai_answer,
        sources=sources,
        timestamp=timestamp,
    )
