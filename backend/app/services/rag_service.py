"""RAG Service Orchestrator.

Integrates the retriever and LLM services to perform semantic search,
prompt construction with conversation history, citation injection,
and structured generation.
"""

import threading
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from google.genai import types
from pydantic import BaseModel, Field
import structlog

from app.models.query import SourceChunk, StreamChunk
from app.services.llm_service import LLMService, get_llm_service
from app.services.retriever import RetrievedChunk, RetrieverService, get_retriever_service

logger = structlog.get_logger(__name__)


# ── Data Models ───────────────────────────────────────────────────────


class RAGResponse(BaseModel):
    """Structured response for the orchestrated RAG pipeline."""

    question: str = Field(..., description="The user's original query")
    answer: str = Field(..., description="The generated grounded answer from Gemini")
    sources: List[RetrievedChunk] = Field(
        ..., description="The context chunks retrieved as evidence"
    )
    model_used: str = Field(..., description="The name of the LLM model used")
    processing_time_ms: float = Field(
        ..., description="Pipeline execution duration in milliseconds"
    )


# ── Prompt Builder Helper ─────────────────────────────────────────────


def build_rag_prompt(
    question: str,
    sources: List[RetrievedChunk],
    history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """Construct the contextualized RAG prompt.

    Integrates user question, retrieved source contexts, citation guidelines,
    and conversation history.

    Args:
        question: The user query string.
        sources: A list of RetrievedChunk objects.
        history: Optional list of previous chat history dicts (role/content).

    Returns:
        The final formatted prompt string.
    """
    history_str = ""
    if history:
        history_parts = []
        for turn in history:
            role = turn.get("role", "user")
            content = turn.get("content", "")
            prefix = "User" if role == "user" else "Assistant"
            history_parts.append(f"{prefix}: {content}")
        history_str = (
            "## Conversation History\n\n"
            + "\n".join(history_parts)
            + "\n\n---\n\n"
        )

    context_parts = []
    for idx, source in enumerate(sources, 1):
        page_info = f", Page {source.page_number}" if source.page_number else ""
        context_parts.append(
            f"[Source {idx}: Document: {source.document_name}{page_info}]\n"
            f"Content: {source.chunk_text}"
        )
    context_str = "\n\n---\n\n".join(context_parts)

    return f"""{history_str}## Retrieved Document Context

{context_str}

---

## Instructions

Answer the current question strictly using the retrieved context above.
Ensure you cite the sources (e.g. "[Source 1]" or "according to test.pdf") when stating facts.

## Current Question

User: {question}

Assistant:"""


# ── RAG Service ───────────────────────────────────────────────────────


class RAGService:
    """Orchestrates the semantic Q&A RAG pipeline.

    Coordinates RetrieverService and LLMService to yield structured,
    grounded responses.
    """

    def __init__(
        self,
        retriever: Optional[RetrieverService] = None,
        llm: Optional[LLMService] = None,
    ) -> None:
        """Initialize the RAG service.

        Args:
            retriever: Optional RetrieverService dependency.
            llm: Optional LLMService dependency.
        """
        self.retriever = retriever or get_retriever_service()
        self.llm = llm or get_llm_service()
        logger.info("RAG service initialized")

    async def query(
        self,
        question: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> RAGResponse:
        """Run the full Q&A RAG pipeline.

        Args:
            question: The user query/question.
            top_k: The number of contexts to retrieve. Defaults to 5.
            document_ids: Optional document IDs to filter by.
            history: Optional conversation history turns.
            temperature: Optional sampling temperature override.
            max_output_tokens: Optional max output tokens override.

        Returns:
            The structured RAGResponse object.
        """
        start_time = time.time()
        logger.info("Executing RAG query pipeline", question=question[:50])

        # 1. Retrieve contexts
        sources = await self.retriever.retrieve(
            question=question,
            top_k=top_k,
            document_ids=document_ids,
        )

        if not sources:
            processing_time = round((time.time() - start_time) * 1000, 2)
            return RAGResponse(
                question=question,
                answer="I could not find relevant context in your documents to answer this question.",
                sources=[],
                model_used=self.llm.model_name,
                processing_time_ms=processing_time,
            )

        # 2. Build prompt
        prompt = build_rag_prompt(question, sources, history)
        temp = temperature if temperature is not None else 0.2
        max_tokens = max_output_tokens or 4096

        # 3. Call LLM
        try:
            response = self.llm._run_with_retry(
                self.llm.client.models.generate_content,
                model=self.llm.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temp,
                    max_output_tokens=max_tokens,
                ),
            )
            answer = response.text or "Unable to generate a response."
        except Exception as e:
            logger.error("RAG pipeline LLM execution failed", error=str(e))
            raise

        processing_time = round((time.time() - start_time) * 1000, 2)

        return RAGResponse(
            question=question,
            answer=answer,
            sources=sources,
            model_used=self.llm.model_name,
            processing_time_ms=processing_time,
        )

    async def query_stream(
        self,
        question: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream the RAG pipeline response token-by-token as SSE.

        Yields Server-Sent Event formatted SSE strings.

        Args:
            question: The user query/question.
            top_k: The number of contexts to retrieve. Defaults to 5.
            document_ids: Optional document IDs to filter by.
            history: Optional conversation history turns.
            temperature: Optional sampling temperature override.
            max_output_tokens: Optional max output tokens override.

        Yields:
            SSE formatted JSON strings.
        """
        sources = await self.retriever.retrieve(
            question=question,
            top_k=top_k,
            document_ids=document_ids,
        )

        if not sources:
            error_chunk = StreamChunk(
                type="error",
                error="No relevant context found in your documents for this question.",
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"
            return

        # Emit sources first (mapping RetrievedChunks to SourceChunks)
        mapped_sources = [
            SourceChunk(
                document_id="",
                document_filename=chunk.document_name,
                chunk_index=0,
                content=chunk.chunk_text,
                relevance_score=chunk.similarity_score,
                page_number=chunk.page_number,
            )
            for chunk in sources
        ]
        sources_chunk = StreamChunk(type="sources", sources=mapped_sources)
        yield f"data: {sources_chunk.model_dump_json()}\n\n"

        prompt = build_rag_prompt(question, sources, history)
        temp = temperature if temperature is not None else 0.2
        max_tokens = max_output_tokens or 4096

        try:
            # Stream from Gemini with retry wrapper
            response = self.llm._run_with_retry(
                self.llm.client.models.generate_content_stream,
                model=self.llm.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temp,
                    max_output_tokens=max_tokens,
                ),
            )

            for chunk in response:
                if chunk.text:
                    token_chunk = StreamChunk(type="token", content=chunk.text)
                    yield f"data: {token_chunk.model_dump_json()}\n\n"

            # Completion
            done_chunk = StreamChunk(type="done")
            yield f"data: {done_chunk.model_dump_json()}\n\n"

        except Exception as e:
            logger.error("RAG pipeline streaming error", error=str(e))
            error_chunk = StreamChunk(type="error", error=str(e))
            yield f"data: {error_chunk.model_dump_json()}\n\n"


# Cached singleton RAG service
_rag_service_instance: Optional[RAGService] = None
_rag_lock = threading.Lock()


def get_rag_service(
    retriever: Optional[RetrieverService] = None,
    llm: Optional[LLMService] = None,
) -> RAGService:
    """Get the cached singleton RAG service instance.

    Args:
        retriever: Optional RetrieverService dependency.
        llm: Optional LLMService dependency.

    Returns:
        The singleton instance of RAGService.
    """
    global _rag_service_instance
    if _rag_service_instance is None:
        with _rag_lock:
            if _rag_service_instance is None:
                _rag_service_instance = RAGService(retriever=retriever, llm=llm)
    return _rag_service_instance
