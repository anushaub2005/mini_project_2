"""Analytics aggregation service."""

import json
from collections import Counter

from app.database.db import db_session
from app.models.schemas import (
    AnalyticsResponse,
    FileTypeCount,
    StatusCount,
    TopQueriedDocument,
)
from app.services.document_service import _row_to_document
from app.services.rag_service import _row_to_chat


def get_analytics() -> AnalyticsResponse:
    with db_session() as conn:
        doc_stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_documents,
                SUM(CASE WHEN processing_status = 'completed' THEN 1 ELSE 0 END) AS processed_documents,
                SUM(CASE WHEN processing_status = 'failed' THEN 1 ELSE 0 END) AS failed_documents,
                SUM(CASE WHEN processing_status IN ('pending', 'processing') THEN 1 ELSE 0 END) AS processing_documents,
                COALESCE(SUM(chunk_count), 0) AS total_chunks
            FROM documents
            """
        ).fetchone()

        total_questions = conn.execute("SELECT COUNT(*) AS cnt FROM chat_history").fetchone()["cnt"]

        status_rows = conn.execute(
            "SELECT processing_status AS status, COUNT(*) AS count FROM documents GROUP BY processing_status"
        ).fetchall()

        type_rows = conn.execute(
            "SELECT UPPER(file_type) AS file_type, COUNT(*) AS count FROM documents GROUP BY UPPER(file_type)"
        ).fetchall()

        recent_doc_rows = conn.execute(
            "SELECT * FROM documents ORDER BY upload_date DESC LIMIT 5"
        ).fetchall()

        recent_chat_rows = conn.execute(
            "SELECT * FROM chat_history ORDER BY timestamp DESC LIMIT 5"
        ).fetchall()

        all_chat_sources = conn.execute(
            "SELECT source_document FROM chat_history"
        ).fetchall()

    # Count most frequently queried documents from chat citations
    doc_query_counter: Counter[tuple[str, str]] = Counter()
    for row in all_chat_sources:
        try:
            sources = json.loads(row["source_document"] or "[]")
            seen_in_chat = set()
            for src in sources:
                doc_id = src.get("document_id")
                doc_name = src.get("document_name")
                if doc_id and doc_name and doc_id not in seen_in_chat:
                    seen_in_chat.add(doc_id)
                    doc_query_counter[(doc_id, doc_name)] += 1
        except Exception:
            continue

    top_queried = [
        TopQueriedDocument(document_id=doc_id, document_name=doc_name, query_count=count)
        for (doc_id, doc_name), count in doc_query_counter.most_common(5)
    ]

    return AnalyticsResponse(
        total_documents=int(doc_stats["total_documents"] or 0),
        processed_documents=int(doc_stats["processed_documents"] or 0),
        failed_documents=int(doc_stats["failed_documents"] or 0),
        processing_documents=int(doc_stats["processing_documents"] or 0),
        total_chunks=int(doc_stats["total_chunks"] or 0),
        total_questions=int(total_questions or 0),
        status_breakdown=[StatusCount(status=r["status"], count=r["count"]) for r in status_rows],
        file_type_breakdown=[
            FileTypeCount(file_type=r["file_type"], count=r["count"]) for r in type_rows
        ],
        top_queried_documents=top_queried,
        recent_documents=[_row_to_document(r) for r in recent_doc_rows],
        recent_chats=[_row_to_chat(r) for r in recent_chat_rows],
    )
