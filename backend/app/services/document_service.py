"""Document ingestion, storage, status tracking, and deletion service."""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import HTTPException

from app.config import get_settings
from app.database.db import db_session
from app.models.schemas import DocumentOut
from app.rag.embeddings import embed_texts
from app.rag.vector_store import get_vector_store
from app.services.document_processor import chunk_pages, extract_text_from_file


def _row_to_document(row) -> DocumentOut:
    return DocumentOut(
        id=row["id"],
        name=row["name"],
        file_type=row["file_type"],
        file_size=row["file_size"],
        upload_date=row["upload_date"],
        processing_status=row["processing_status"],
        progress=row["progress"],
        page_count=row["page_count"],
        chunk_count=row["chunk_count"],
        error_message=row["error_message"],
    )


def check_duplicate(file_hash: str) -> Optional[DocumentOut]:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE file_hash = ? AND processing_status != 'failed' LIMIT 1",
            (file_hash,),
        ).fetchone()
        return _row_to_document(row) if row else None


def process_and_store_document(
    filename: str,
    file_type: str,
    raw_bytes: bytes,
    file_hash: str,
) -> DocumentOut:
    """Save uploaded file, extract text, chunk, embed, and persist metadata + vectors."""
    existing = check_duplicate(file_hash)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate file: '{filename}' matches already uploaded '{existing.name}'.",
        )

    settings = get_settings()
    settings.resolved_upload_dir.mkdir(parents=True, exist_ok=True)

    doc_id = str(uuid.uuid4())
    stored_filename = f"{doc_id}_{filename}"
    stored_path = settings.resolved_upload_dir / stored_filename
    stored_path.write_bytes(raw_bytes)

    now_iso = datetime.now(timezone.utc).isoformat()
    file_size = len(raw_bytes)

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO documents (
                id, name, file_type, file_size, file_hash, stored_path,
                upload_date, processing_status, progress, page_count, chunk_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'processing', 15, 0, 0)
            """,
            (doc_id, filename, file_type, file_size, file_hash, str(stored_path), now_iso),
        )

    added_embedding_ids: List[int] = []
    try:
        # Step 1: Extract text
        pages = extract_text_from_file(stored_path, file_type)
        page_count = len(pages)
        _update_progress(doc_id, "processing", 40, page_count=page_count)

        # Step 2: Chunk text
        chunks = chunk_pages(pages)
        if not chunks:
            raise ValueError("Document produced no text chunks after processing.")
        _update_progress(doc_id, "processing", 60, page_count=page_count)

        # Step 3: Generate embeddings
        texts = [c.chunk_text for c in chunks]
        embeddings = embed_texts(texts)
        _update_progress(doc_id, "processing", 85, page_count=page_count)

        # Step 4: Store vectors in FAISS
        vector_store = get_vector_store()
        added_embedding_ids = vector_store.add_embeddings(embeddings)

        # Step 5: Persist chunks and finalize document status in SQLite
        with db_session() as conn:
            for chunk, emb_id in zip(chunks, added_embedding_ids):
                conn.execute(
                    """
                    INSERT INTO document_chunks (
                        id, document_id, chunk_text, page_number, chunk_index, embedding_ref
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        doc_id,
                        chunk.chunk_text,
                        chunk.page_number,
                        chunk.chunk_index,
                        emb_id,
                    ),
                )
            conn.execute(
                """
                UPDATE documents
                SET processing_status = 'completed',
                    progress = 100,
                    page_count = ?,
                    chunk_count = ?,
                    error_message = NULL
                WHERE id = ?
                """,
                (page_count, len(chunks), doc_id),
            )
    except Exception as exc:
        if added_embedding_ids:
            try:
                get_vector_store().remove_ids(added_embedding_ids)
            except Exception:
                pass
        with db_session() as conn:
            conn.execute(
                """
                UPDATE documents
                SET processing_status = 'failed',
                    progress = 0,
                    error_message = ?
                WHERE id = ?
                """,
                (str(exc), doc_id),
            )
        raise HTTPException(status_code=422, detail=f"Failed to process '{filename}': {exc}") from exc

    return get_document(doc_id)


def _update_progress(
    doc_id: str,
    status: str,
    progress: int,
    page_count: Optional[int] = None,
) -> None:
    with db_session() as conn:
        if page_count is not None:
            conn.execute(
                "UPDATE documents SET processing_status = ?, progress = ?, page_count = ? WHERE id = ?",
                (status, progress, page_count, doc_id),
            )
        else:
            conn.execute(
                "UPDATE documents SET processing_status = ?, progress = ? WHERE id = ?",
                (status, progress, doc_id),
            )


def list_documents() -> List[DocumentOut]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY upload_date DESC"
        ).fetchall()
        return [_row_to_document(r) for r in rows]


def get_document(document_id: str) -> DocumentOut:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found.")
        return _row_to_document(row)


def delete_document(document_id: str) -> None:
    with db_session() as conn:
        doc_row = conn.execute(
            "SELECT * FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if not doc_row:
            raise HTTPException(status_code=404, detail="Document not found.")

        chunk_rows = conn.execute(
            "SELECT embedding_ref FROM document_chunks WHERE document_id = ?",
            (document_id,),
        ).fetchall()
        embedding_ids = [int(r["embedding_ref"]) for r in chunk_rows]

        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    # Remove vectors from FAISS
    if embedding_ids:
        get_vector_store().remove_ids(embedding_ids)

    # Remove physical file
    stored_path = Path(doc_row["stored_path"])
    if stored_path.exists():
        try:
            stored_path.unlink()
        except OSError:
            pass
