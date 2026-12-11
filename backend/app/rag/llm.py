"""Gemini LLM integration and connectivity verification for RAG."""

import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

from google import genai
from google.genai import types

from app.config import get_settings

NOT_FOUND_MESSAGE = "I could not find this information in your uploaded documents."

SYSTEM_INSTRUCTION = f"""You are a Retrieval-Augmented Document Intelligence Assistant.
Follow these strict rules:
1. Answer the user's question using ONLY the provided document context excerpts.
2. Do NOT invent, extrapolate, or use outside knowledge.
3. If the answer cannot be determined from the provided document context, respond with EXACTLY:
   "{NOT_FOUND_MESSAGE}"
4. When answering, cite the supporting document name(s) and page number(s) inline, e.g. [report.pdf, Page 3].
5. Use conversation history only to resolve follow-up references (like "it", "that section", "explain more"), while still grounding all factual claims in the retrieved document context.
"""


class LLMNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or unconfigured."""


class LLMAuthenticationError(RuntimeError):
    """Raised when GEMINI_API_KEY is rejected by the Gemini API."""


class LLMGenerationError(RuntimeError):
    """Raised when the Gemini API call fails."""


@dataclass
class GeminiStatus:
    configured: bool
    status: str  # connected | missing | invalid_key | invalid_model | quota_exceeded | unreachable
    message: str


_status_lock = threading.Lock()
_cached_status_key: Optional[tuple[str, str]] = None
_cached_status_time: float = 0.0
_cached_status_val: Optional[GeminiStatus] = None
_STATUS_TTL_SECONDS = 60.0


def _classify_gemini_error(exc: Exception, model_name: str) -> tuple[str, str]:
    err_text = str(exc)
    err_upper = err_text.upper()

    if (
        "API_KEY_INVALID" in err_upper
        or "API KEY NOT VALID" in err_upper
        or "INVALID ARGUMENT" in err_upper
        and "API KEY" in err_upper
        or "UNAUTHENTICATED" in err_upper
        or "PERMISSION_DENIED" in err_upper
        or "401" in err_upper
        or "403" in err_upper
    ):
        return (
            "invalid_key",
            "Invalid Gemini API key. Please verify GEMINI_API_KEY in backend/.env.",
        )

    if "404" in err_upper or "NOT_FOUND" in err_upper or "IS NOT FOUND" in err_upper:
        return (
            "invalid_model",
            f"Gemini model '{model_name}' was not found or is not supported by your API key.",
        )

    if "429" in err_upper or "RESOURCE_EXHAUSTED" in err_upper or "QUOTA" in err_upper:
        return (
            "quota_exceeded",
            "Gemini API quota exceeded. Check your Google AI Studio quota or billing.",
        )

    return (
        "unreachable",
        "Unable to reach the Gemini API. Check your internet connection and API key.",
    )


def check_gemini_status(force_refresh: bool = False) -> GeminiStatus:
    """Verify GEMINI_API_KEY presence and test lightweight connectivity to Gemini API."""
    global _cached_status_key, _cached_status_time, _cached_status_val

    settings = get_settings()
    api_key = settings.effective_gemini_api_key
    model_name = settings.gemini_model.strip() or "gemini-2.5-flash"

    if not api_key:
        return GeminiStatus(
            configured=False,
            status="missing",
            message="Gemini API Key Required: Set GEMINI_API_KEY in backend/.env and restart the backend server.",
        )

    cache_key = (api_key, model_name)
    now = time.monotonic()

    with _status_lock:
        if (
            not force_refresh
            and _cached_status_val is not None
            and _cached_status_key == cache_key
            and (now - _cached_status_time) < _STATUS_TTL_SECONDS
        ):
            return _cached_status_val

    try:
        client = genai.Client(api_key=api_key)
        client.models.get(model=model_name)
        result = GeminiStatus(
            configured=True,
            status="connected",
            message=f"Connected to Gemini API ({model_name}).",
        )
    except Exception as exc:
        err_status, err_message = _classify_gemini_error(exc, model_name)
        result = GeminiStatus(
            configured=False,
            status=err_status,
            message=err_message,
        )

    with _status_lock:
        _cached_status_key = cache_key
        _cached_status_time = time.monotonic()
        _cached_status_val = result

    return result


def generate_rag_answer(
    question: str,
    retrieved_chunks: List[Dict],
    recent_history: List[Dict],
) -> str:
    settings = get_settings()
    api_key = settings.effective_gemini_api_key
    if not api_key:
        raise LLMNotConfiguredError(
            "GEMINI_API_KEY is not configured. Add your Gemini API key to backend/.env and restart the backend server."
        )

    if not retrieved_chunks:
        return NOT_FOUND_MESSAGE

    context_blocks: List[str] = []
    for idx, chunk in enumerate(retrieved_chunks, start=1):
        context_blocks.append(
            f"[Source {idx}: {chunk['document_name']} | Page {chunk['page_number']} | Relevance: {chunk['score']:.3f}]\n"
            f"{chunk['chunk_text']}"
        )
    context_text = "\n\n---\n\n".join(context_blocks)

    history_lines: List[str] = []
    for item in recent_history[-4:]:
        history_lines.append(f"User: {item['user_question']}")
        history_lines.append(f"Assistant: {item['ai_answer']}")
    history_text = "\n".join(history_lines) if history_lines else "None"

    prompt = (
        f"### Recent Conversation History\n{history_text}\n\n"
        f"### Retrieved Document Context\n{context_text}\n\n"
        f"### User Question\n{question}\n\n"
        f"### Answer"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
            ),
        )
        answer = (response.text or "").strip()
        return answer or NOT_FOUND_MESSAGE
    except Exception as exc:
        err_status, err_message = _classify_gemini_error(exc, settings.gemini_model)
        if err_status == "invalid_key":
            raise LLMAuthenticationError(err_message) from exc
        raise LLMGenerationError(err_message) from exc
