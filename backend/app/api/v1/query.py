"""
Query API — RAG-powered document Q&A with streaming support
"""

import time
from typing import AsyncGenerator

import structlog
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.models.query import QueryRequest, QueryResponse
from app.services.llm_service import get_llm_service
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/query", tags=["Query"])
logger = structlog.get_logger(__name__)


@router.post(
    "",
    summary="RAG Query",
    description="""
Submit a natural language question and receive an AI-generated answer
grounded in your uploaded documents.

Set `stream: true` (default) to receive a real-time token stream via SSE.
Set `stream: false` to receive the complete response at once.
    """,
)
async def query_documents(request: QueryRequest):
    """
    Perform a RAG query over indexed documents.
    - Retrieves top-K semantically similar chunks from ChromaDB
    - Feeds them as context to Gemini 2.5 Flash
    - Returns AI answer with source citations
    """
    vector_store = get_vector_store()
    llm_service = get_llm_service()

    # Check documents exist
    if request.document_ids:
        # Validate requested doc IDs exist
        all_ids = await vector_store.get_all_document_ids()
        invalid = set(request.document_ids) - set(all_ids)
        if invalid:
            raise HTTPException(
                status_code=400,
                detail=f"Document IDs not found: {list(invalid)}",
            )

    # Semantic retrieval
    sources = await vector_store.query(
        query_text=request.question,
        top_k=request.top_k or 5,
        document_ids=request.document_ids if request.document_ids else None,
    )

    logger.info(
        "RAG query",
        question=request.question[:80],
        sources_found=len(sources),
        stream=request.stream,
    )

    # Streaming response (SSE)
    if request.stream:
        return StreamingResponse(
            llm_service.query_stream(request.question, sources),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )

    # Non-streaming response
    response = await llm_service.query(request.question, sources)
    return response
