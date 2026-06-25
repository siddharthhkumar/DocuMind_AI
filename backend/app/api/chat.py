"""
Chat API Router — RAG-powered document chat with streaming support.
"""

import json
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

import structlog
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from google.genai import types

from app.models.chat import ChatCitation, ChatRequest, ChatResponse, ChatSource
from app.services.rag_service import build_rag_prompt, get_rag_service
from app.services.retriever import RetrievedChunk

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Chat"])


def extract_citations(
    answer: str, sources: List[RetrievedChunk]
) -> List[Dict[str, Any]]:
    """Extract source citations from AI answer text based on source context items.

    Matches patterns like [Source X], [Source: X], [Source-X], or Source X.
    """
    patterns = [
        r"\[[Ss]ource\s*[:\-]?\s*(\d+)\]",  # [Source X] or [Source: X] or [source-X]
        r"[Ss]ource\s+(\d+)",  # Source X
    ]

    citations = []
    seen = set()

    for pattern in patterns:
        found = re.findall(pattern, answer)
        for idx_str in found:
            try:
                idx = int(idx_str) - 1
                if 0 <= idx < len(sources):
                    if idx not in seen:
                        seen.add(idx)
                        source = sources[idx]
                        citations.append(
                            {
                                "source_label": f"[Source {idx + 1}]",
                                "document_name": source.document_name,
                                "page_number": source.page_number,
                                "chunk_text": source.chunk_text,
                            }
                        )
            except ValueError:
                continue
    return citations


async def chat_non_streaming(request: ChatRequest) -> ChatResponse:
    """Execute RAG chat generation in a non-streaming manner."""
    start_time = time.time()
    rag_service = get_rag_service()

    # Map input history turns
    history_list = []
    if request.history:
        for turn in request.history:
            history_list.append({"role": turn.role, "content": turn.content})

    # 1. Retrieve chunks
    sources = await rag_service.retriever.retrieve(
        question=request.question,
        top_k=request.top_k or 5,
        document_ids=request.document_ids,
    )

    if not sources:
        response_time = round(time.time() - start_time, 3)
        return ChatResponse(
            answer="I could not find relevant context in your documents to answer this question.",
            citations=[],
            sources=[],
            response_time=response_time,
        )

    # 2. Build prompt
    prompt = build_rag_prompt(request.question, sources, history_list)

    # 3. Call Gemini
    try:
        response = rag_service.llm._run_with_retry(
            rag_service.llm.client.models.generate_content,
            model=rag_service.llm.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=4096,
            ),
        )
        answer = response.text or "Unable to generate a response."
    except Exception as e:
        logger.error("Chat non-streaming Gemini call failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"GenAI execution failed: {str(e)}",
        )

    # 4. Extract citations
    citations_data = extract_citations(answer, sources)
    citations = [ChatCitation(**c) for c in citations_data]

    # Map sources to ChatSource format
    mapped_sources = [
        ChatSource(
            document_name=s.document_name,
            page_number=s.page_number,
            chunk_text=s.chunk_text,
            similarity_score=s.similarity_score,
        )
        for s in sources
    ]

    response_time = round(time.time() - start_time, 3)

    return ChatResponse(
        answer=answer,
        citations=citations,
        sources=mapped_sources,
        response_time=response_time,
    )


async def chat_stream_generator(request: ChatRequest) -> AsyncGenerator[str, None]:
    """Stream RAG chat responses token-by-token as SSE events."""
    start_time = time.time()
    rag_service = get_rag_service()

    history_list = []
    if request.history:
        for turn in request.history:
            history_list.append({"role": turn.role, "content": turn.content})

    # 1. Retrieve chunks
    sources = await rag_service.retriever.retrieve(
        question=request.question,
        top_k=request.top_k or 5,
        document_ids=request.document_ids,
    )

    # Map sources
    mapped_sources = [
        ChatSource(
            document_name=s.document_name,
            page_number=s.page_number,
            chunk_text=s.chunk_text,
            similarity_score=s.similarity_score,
        )
        for s in sources
    ]

    # Yield sources first
    yield f"data: {json.dumps({'type': 'sources', 'sources': [s.model_dump() for s in mapped_sources]})}\n\n"

    if not sources:
        response_time = round(time.time() - start_time, 3)
        yield f"data: {json.dumps({'type': 'done', 'answer': 'I could not find relevant context in your documents to answer this question.', 'citations': [], 'sources': [], 'response_time': response_time})}\n\n"
        return

    # 2. Build prompt
    prompt = build_rag_prompt(request.question, sources, history_list)

    # 3. Call Gemini stream
    full_answer = ""
    try:
        response = rag_service.llm._run_with_retry(
            rag_service.llm.client.models.generate_content_stream,
            model=rag_service.llm.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=4096,
            ),
        )

        for chunk in response:
            if chunk.text:
                full_answer += chunk.text
                yield f"data: {json.dumps({'type': 'token', 'content': chunk.text})}\n\n"

    except Exception as e:
        logger.error("Chat streaming Gemini call failed", error=str(e))
        yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        return

    # 4. Extract citations
    citations_data = extract_citations(full_answer, sources)

    # Yield citations
    yield f"data: {json.dumps({'type': 'citations', 'citations': citations_data})}\n\n"

    # Yield done event with full response mapping
    response_time = round(time.time() - start_time, 3)
    yield f"data: {json.dumps({'type': 'done', 'answer': full_answer, 'citations': citations_data, 'sources': [s.model_dump() for s in mapped_sources], 'response_time': response_time})}\n\n"


@router.post(
    "/chat",
    summary="Chat with Documents",
    description="Submit a question with conversation history and receive a RAG-grounded response.",
    response_model=ChatResponse,
)
async def chat(request: ChatRequest):
    """POST /chat endpoint.

    Supports both streaming and non-streaming modes based on the request schema.
    """
    if request.stream:
        return StreamingResponse(
            chat_stream_generator(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )
    else:
        return await chat_non_streaming(request)
