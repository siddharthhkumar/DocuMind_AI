"""
Pydantic models for Document upload, metadata, and responses.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class DocumentType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"


# ── Request Models ────────────────────────────────────────────


class DocumentUploadMetadata(BaseModel):
    """Optional metadata sent alongside document upload."""
    title: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    tags: list[str] = Field(default_factory=list)


class DocumentUpdateRequest(BaseModel):
    """Request schema for updating document metadata (renaming, etc.)."""
    title: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)


# ── Response Models ───────────────────────────────────────────


class DocumentMetadata(BaseModel):
    """Full document metadata returned by the API."""
    id: str = Field(..., description="Unique document identifier")
    filename: str
    original_filename: str
    document_type: DocumentType
    title: Optional[str] = None
    description: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    file_size_bytes: int
    chunk_count: int = Field(default=0)
    status: DocumentStatus = DocumentStatus.PROCESSING
    created_at: datetime
    updated_at: datetime

    # Rich metadata properties stored in PostgreSQL
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[str] = None
    page_count: int = 0
    language: Optional[str] = "en"

    # AI generated summary fields
    summary_executive: Optional[str] = None
    summary_topics: list[str] = Field(default_factory=list)
    summary_findings: list[str] = Field(default_factory=list)
    summary_action_items: list[str] = Field(default_factory=list)
    summary_terms: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    """Paginated document list response."""
    documents: list[DocumentMetadata]
    total: int
    page: int
    page_size: int


class DocumentUploadResponse(BaseModel):
    """Response after successful document upload."""
    document: Optional[DocumentMetadata] = None  # for backwards compatibility
    documents: list[DocumentMetadata]
    message: str = "Documents uploaded and processing started"


class DocumentDeleteResponse(BaseModel):
    """Response after document deletion."""
    id: str
    message: str = "Document deleted successfully"
