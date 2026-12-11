"""Application configuration loaded from environment variables and backend/.env."""

import os
import threading
from pathlib import Path
from typing import List, Optional

from dotenv import dotenv_values, load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = BACKEND_DIR / ".env"

PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "your_actual_gemini_api_key",
    "replace_with_your_gemini_api_key",
}


def _clean_secret(value: Optional[str]) -> str:
    if not value:
        return ""
    return value.strip().strip('"').strip("'").strip()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    google_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    embedding_model: str = "all-MiniLM-L6-v2"

    max_file_size_mb: int = 25
    allowed_extensions: str = "pdf,docx,txt"

    database_path: str = "rag_assistant.db"
    upload_dir: str = "uploads"
    vector_store_dir: str = "vector_store"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    @property
    def effective_gemini_api_key(self) -> str:
        primary = _clean_secret(self.gemini_api_key)
        if primary and primary.lower() not in PLACEHOLDER_KEYS:
            return primary
        fallback = _clean_secret(self.google_api_key)
        if fallback and fallback.lower() not in PLACEHOLDER_KEYS:
            return fallback
        return ""

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_extension_set(self) -> set[str]:
        return {
            ext.strip().lower().lstrip(".")
            for ext in self.allowed_extensions.split(",")
            if ext.strip()
        }

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else BACKEND_DIR / p

    @property
    def resolved_upload_dir(self) -> Path:
        p = Path(self.upload_dir)
        return p if p.is_absolute() else BACKEND_DIR / p

    @property
    def resolved_vector_store_dir(self) -> Path:
        p = Path(self.vector_store_dir)
        return p if p.is_absolute() else BACKEND_DIR / p

    @property
    def is_llm_configured(self) -> bool:
        return bool(self.effective_gemini_api_key)


_settings_lock = threading.Lock()
_cached_settings: Optional[Settings] = None
_last_env_mtime_ns: Optional[int] = None


def _sync_dotenv_if_changed() -> bool:
    """Load backend/.env via python-dotenv on initial startup or when modified."""
    global _last_env_mtime_ns
    if not ENV_FILE_PATH.exists():
        return False

    mtime_ns = ENV_FILE_PATH.stat().st_mtime_ns
    if _last_env_mtime_ns is None:
        # Initial load: respect explicit OS/test env vars, populate unset vars from backend/.env
        load_dotenv(dotenv_path=ENV_FILE_PATH, override=False)
        # If OS env has an empty/placeholder GEMINI_API_KEY while .env has a real key, use .env's key
        env_values = dotenv_values(ENV_FILE_PATH)
        file_key = _clean_secret(env_values.get("GEMINI_API_KEY"))
        current_env_key = _clean_secret(os.environ.get("GEMINI_API_KEY"))
        if (
            current_env_key.lower() in PLACEHOLDER_KEYS
            and file_key
            and file_key.lower() not in PLACEHOLDER_KEYS
        ):
            os.environ["GEMINI_API_KEY"] = file_key
        _last_env_mtime_ns = mtime_ns
        return True

    if mtime_ns != _last_env_mtime_ns:
        load_dotenv(dotenv_path=ENV_FILE_PATH, override=True)
        _last_env_mtime_ns = mtime_ns
        return True

    return False


def get_settings() -> Settings:
    global _cached_settings
    with _settings_lock:
        env_reloaded = _sync_dotenv_if_changed()
        if _cached_settings is None or env_reloaded:
            _cached_settings = Settings()
        return _cached_settings


def _clear_settings_cache() -> None:
    global _cached_settings
    with _settings_lock:
        _cached_settings = None


get_settings.cache_clear = _clear_settings_cache  # type: ignore[attr-defined]
