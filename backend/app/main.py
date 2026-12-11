"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database.db import init_db
from app.models.schemas import HealthResponse
from app.rag.llm import check_gemini_status
from app.rag.vector_store import get_vector_store
from app.routes.analytics import router as analytics_router
from app.routes.chat import router as chat_router
from app.routes.documents import router as documents_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.resolved_upload_dir.mkdir(parents=True, exist_ok=True)
    settings.resolved_vector_store_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    get_vector_store()
    yield


settings = get_settings()

app = FastAPI(
    title="Retrieval-Augmented Document Intelligence Assistant",
    description="End-to-end RAG API for document ingestion, vector indexing, and grounded Q&A.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check():
    cfg = get_settings()
    store = get_vector_store()
    gemini = check_gemini_status()
    return HealthResponse(
        status="ok",
        llm_configured=gemini.configured,
        llm_status=gemini.status,
        llm_message=gemini.message,
        llm_model=cfg.gemini_model,
        embedding_model=cfg.embedding_model,
        vector_count=store.total_vectors,
    )


app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(analytics_router)

# Serve built React frontend when available (single-link execution)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
