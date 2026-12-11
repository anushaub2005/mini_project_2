"""Document text extraction and chunking with page-number preservation."""

from dataclasses import dataclass
from pathlib import Path
from typing import List

from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass
class ExtractedPage:
    page_number: int
    text: str


@dataclass
class TextChunk:
    chunk_text: str
    page_number: int
    chunk_index: int


def extract_text_from_file(file_path: Path, file_type: str) -> List[ExtractedPage]:
    """Extract text per page/section from PDF, DOCX, or TXT files."""
    ext = file_type.lower().lstrip(".")

    if ext == "pdf":
        return _extract_pdf(file_path)
    if ext == "docx":
        return _extract_docx(file_path)
    if ext == "txt":
        return _extract_txt(file_path)

    raise ValueError(f"Unsupported file type: {file_type}")


def _extract_pdf(file_path: Path) -> List[ExtractedPage]:
    try:
        reader = PdfReader(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupted or unreadable PDF file: {exc}") from exc

    pages: List[ExtractedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        cleaned = _normalize_whitespace(raw)
        if cleaned:
            pages.append(ExtractedPage(page_number=idx, text=cleaned))

    if not pages:
        raise ValueError(
            "No extractable text found in PDF. The file may be empty or scanned images."
        )
    return pages


def _extract_docx(file_path: Path) -> List[ExtractedPage]:
    try:
        doc = DocxDocument(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupted or unreadable DOCX file: {exc}") from exc

    blocks: List[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            blocks.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))

    if not blocks:
        raise ValueError("No extractable text found in DOCX file.")

    # DOCX does not store rendered page numbers; group ~2500 chars per virtual page
    pages: List[ExtractedPage] = []
    current_buf: List[str] = []
    current_len = 0
    page_num = 1

    for block in blocks:
        current_buf.append(block)
        current_len += len(block) + 1
        if current_len >= 2500:
            pages.append(ExtractedPage(page_number=page_num, text="\n".join(current_buf)))
            current_buf = []
            current_len = 0
            page_num += 1

    if current_buf:
        pages.append(ExtractedPage(page_number=page_num, text="\n".join(current_buf)))

    return pages


def _extract_txt(file_path: Path) -> List[ExtractedPage]:
    raw_bytes = file_path.read_bytes()
    text = ""
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    cleaned = _normalize_whitespace(text)
    if not cleaned:
        raise ValueError("No extractable text found in TXT file.")

    # Split large text files into virtual pages of ~2500 chars for citation clarity
    pages: List[ExtractedPage] = []
    step = 2500
    for idx, start in enumerate(range(0, len(cleaned), step), start=1):
        segment = cleaned[start : start + step].strip()
        if segment:
            pages.append(ExtractedPage(page_number=idx, text=segment))
    return pages


def _normalize_whitespace(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def chunk_pages(
    pages: List[ExtractedPage],
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> List[TextChunk]:
    """Split extracted pages into overlapping chunks while preserving page numbers."""
    chunks: List[TextChunk] = []
    global_idx = 0

    for page in pages:
        text = page.text
        if len(text) <= chunk_size:
            chunks.append(
                TextChunk(
                    chunk_text=text,
                    page_number=page.page_number,
                    chunk_index=global_idx,
                )
            )
            global_idx += 1
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            if end < text_len:
                # Prefer breaking on a sentence or whitespace boundary
                split_pos = max(
                    text.rfind(". ", start + chunk_size // 2, end),
                    text.rfind("\n", start + chunk_size // 2, end),
                    text.rfind(" ", start + chunk_size // 2, end),
                )
                if split_pos > start:
                    end = split_pos + 1

            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    TextChunk(
                        chunk_text=piece,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                    )
                )
                global_idx += 1

            if end >= text_len:
                break
            start = max(end - chunk_overlap, start + 1)

    return chunks
