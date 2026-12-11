"""File validation, sanitization, and hashing utilities."""

import hashlib
import re
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile

from app.config import get_settings

FILENAME_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Strip directory paths and unsafe characters from an uploaded filename."""
    base = Path(filename or "document").name
    cleaned = FILENAME_SAFE_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = "document"
    return cleaned[:180]


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


async def validate_and_read_upload(file: UploadFile) -> Tuple[str, str, bytes, str]:
    """Validate extension, non-empty content, and size limit.

    Returns (sanitized_name, extension, raw_bytes, sha256_hex).
    """
    settings = get_settings()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    safe_name = sanitize_filename(file.filename)
    ext = get_file_extension(safe_name)

    if ext not in settings.allowed_extension_set:
        allowed = ", ".join(sorted(settings.allowed_extension_set)).upper()
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed formats: {allowed}.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail=f"File '{safe_name}' is empty.")

    if len(raw_bytes) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File '{safe_name}' exceeds the {settings.max_file_size_mb} MB size limit.",
        )

    file_hash = compute_sha256(raw_bytes)
    return safe_name, ext, raw_bytes, file_hash
