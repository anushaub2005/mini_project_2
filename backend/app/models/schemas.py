"""Pydantic schemas for API requests and responses."""

from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: str
    name: str
    file_type: str
    file_size: int
    upload_date: str
    processing_status: str
    progress: int = 0
    page_count: int = 0
    chunk_count: int = 0
    error_message: Optional[str] = None


class DocumentUploadItem(BaseModel):
    document: Optional[DocumentOut] = None
    filename: str
    status: str
    message: str


class DocumentUploadResponse(BaseModel):
    results: List[DocumentUploadItem]
    uploaded_count: int
    failed_count: int


class SourceCitation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    snippet: str
    score: float


class ChatAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)


class ChatMessageOut(BaseModel):
    id: str
    user_question: str
    ai_answer: str
    sources: List[SourceCitation] = []
    timestamp: str


class StatusCount(BaseModel):
    status: str
    count: int


class FileTypeCount(BaseModel):
    file_type: str
    count: int


class TopQueriedDocument(BaseModel):
    document_id: str
    document_name: str
    query_count: int


class AnalyticsResponse(BaseModel):
    total_documents: int
    processed_documents: int
    failed_documents: int
    processing_documents: int
    total_chunks: int
    total_questions: int
    status_breakdown: List[StatusCount]
    file_type_breakdown: List[FileTypeCount]
    top_queried_documents: List[TopQueriedDocument]
    recent_documents: List[DocumentOut]
    recent_chats: List[ChatMessageOut]


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    llm_status: str = "missing"
    llm_message: str = ""
    llm_model: str
    embedding_model: str
    vector_count: int
