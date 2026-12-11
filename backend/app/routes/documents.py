"""Document upload, listing, inspection, and deletion routes."""

from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import (
    DocumentOut,
    DocumentUploadItem,
    DocumentUploadResponse,
)
from app.services.document_service import (
    delete_document,
    get_document,
    list_documents,
    process_and_store_document,
)
from app.utils.file_utils import validate_and_read_upload

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_documents(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    results: List[DocumentUploadItem] = []
    uploaded_count = 0
    failed_count = 0

    for upload_file in files:
        display_name = upload_file.filename or "unknown"
        try:
            safe_name, ext, raw_bytes, file_hash = await validate_and_read_upload(upload_file)
            doc = process_and_store_document(
                filename=safe_name,
                file_type=ext,
                raw_bytes=raw_bytes,
                file_hash=file_hash,
            )
            results.append(
                DocumentUploadItem(
                    document=doc,
                    filename=safe_name,
                    status="success",
                    message=f"Processed {doc.chunk_count} chunks across {doc.page_count} page(s).",
                )
            )
            uploaded_count += 1
        except HTTPException as exc:
            results.append(
                DocumentUploadItem(
                    document=None,
                    filename=display_name,
                    status="error",
                    message=str(exc.detail),
                )
            )
            failed_count += 1
        except Exception:
            results.append(
                DocumentUploadItem(
                    document=None,
                    filename=display_name,
                    status="error",
                    message=f"Unexpected error while processing '{display_name}'.",
                )
            )
            failed_count += 1

    return DocumentUploadResponse(
        results=results,
        uploaded_count=uploaded_count,
        failed_count=failed_count,
    )


@router.get("", response_model=List[DocumentOut])
def get_all_documents():
    return list_documents()


@router.get("/{document_id}", response_model=DocumentOut)
def get_single_document(document_id: str):
    return get_document(document_id)


@router.delete("/{document_id}")
def remove_document(document_id: str):
    delete_document(document_id)
    return {"status": "deleted", "document_id": document_id}
