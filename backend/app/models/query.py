"""
Pydantic models for RAG query requests and responses.
"""

from typing import Optional
from pydantic import BaseModel, Field


# ── Request Models ────────────────────────────────────────────


class QueryRequest(BaseModel):
    """RAG query request body."""
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Natural language question to answer",
    )
    document_ids: list[str] = Field(
        default_factory=list,
        description="Filter by specific document IDs (empty = search all)",
    )
    top_k: Optional[int] = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of context chunks to retrieve",
    )
    stream: bool = Field(
        default=True,
        description="Whether to stream the response token-by-token",
    )


# ── Response Models ───────────────────────────────────────────


class SourceChunk(BaseModel):
    """A retrieved context chunk used as source evidence."""
    document_id: str
    document_filename: str
    chunk_index: int
    content: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    page_number: Optional[int] = None


class QueryResponse(BaseModel):
    """Full (non-streaming) RAG query response."""
    question: str
    answer: str
    sources: list[SourceChunk]
    model_used: str
    tokens_used: Optional[int] = None
    processing_time_ms: float


class StreamChunk(BaseModel):
    """Individual token chunk for streaming responses."""
    type: str = Field(description="'token' | 'sources' | 'done' | 'error'")
    content: Optional[str] = None
    sources: Optional[list[SourceChunk]] = None
    error: Optional[str] = None
