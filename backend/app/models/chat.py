"""
Pydantic models for chat request and response.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A turn in the conversation history."""

    role: str = Field(
        ...,
        description="Role of the message author (e.g. 'user' or 'assistant')",
    )
    content: str = Field(..., description="Content of the message")


class ChatRequest(BaseModel):
    """Request schema for chat endpoint."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User question to be answered by RAG pipeline",
    )
    history: Optional[List[ChatMessage]] = Field(
        default=None,
        description="Conversation history of message turns",
    )
    document_ids: Optional[List[str]] = Field(
        default=None,
        description="Specific document IDs to filter retrieval context (None/empty = search all)",
    )
    top_k: Optional[int] = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of context chunks to retrieve",
    )
    stream: bool = Field(
        default=False,
        description="Whether to stream the response token-by-token using Server-Sent Events (SSE)",
    )


class ChatCitation(BaseModel):
    """A citation mapping the answer back to a source chunk."""

    source_label: str = Field(
        ..., description="Source identifier label, e.g. '[Source 1]'"
    )
    document_name: str = Field(..., description="Name of the cited document")
    page_number: Optional[int] = Field(
        None, description="Page number of the cited chunk"
    )
    chunk_text: str = Field(..., description="Text content of the cited chunk")


class ChatSource(BaseModel):
    """A retrieved source chunk detail."""

    document_name: str = Field(..., description="The name of the source document")
    page_number: Optional[int] = Field(
        None, description="The page number of the source chunk"
    )
    chunk_text: str = Field(..., description="The text content of the source chunk")
    similarity_score: float = Field(
        ..., description="Relevance score between 0.0 and 1.0"
    )


class ChatResponse(BaseModel):
    """Response schema for non-streaming chat endpoint."""

    answer: str = Field(
        ..., description="AI-generated answer grounded in document context"
    )
    citations: List[ChatCitation] = Field(
        ..., description="Citations mapping statements to sources"
    )
    sources: List[ChatSource] = Field(
        ..., description="Retrieved source document chunks"
    )
    response_time: float = Field(..., description="Response latency in seconds")
