"""LLM Service — Gemini 2.5 Flash RAG.

Handles prompt construction, custom instruction routing, Gemini API execution
with transient-fault retries, executive summarization, and streaming.
"""

from functools import lru_cache
import json
import threading
import time
from typing import Any, AsyncGenerator, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import structlog

from app.config import get_settings
from app.models.query import QueryResponse, SourceChunk, StreamChunk
from app.models.research import ResearchAnalysisSchema

logger = structlog.get_logger(__name__)


# ── Exceptions ────────────────────────────────────────────────────────


class LLMError(Exception):
    """Base exception for all LLM service operations."""

    pass


class LLMRateLimitError(LLMError):
    """Raised when the LLM API rate limit is exceeded (HTTP 429)."""

    pass


class LLMConnectionError(LLMError):
    """Raised when there is a transient connection or timeout error."""

    pass


# ── RAG System Prompt ─────────────────────────────────────────

RAG_SYSTEM_PROMPT = """You are DocuMind AI, an expert document analyst and question-answering assistant.

Your task is to answer questions STRICTLY based on the provided document context.

Rules:
1. Answer ONLY from the provided context. Do not use prior knowledge.
2. If the answer is not in the context, clearly state: "I could not find this information in the provided documents."
3. Always be precise, clear, and well-structured.
4. When referencing information, mention which document it came from.
5. Use markdown formatting for clear, readable responses.
6. If the question is ambiguous, address all reasonable interpretations.

Context Format:
Each context chunk is labeled with [Source: filename, Chunk #N] to help you reference sources.
"""


def _build_rag_prompt(question: str, sources: List[SourceChunk]) -> str:
    """Build the RAG prompt with retrieved context chunks.

    Args:
        question: The user's question.
        sources: A list of SourceChunk retrieved items.

    Returns:
        The formatted prompt text.
    """
    context_parts = []
    for source in sources:
        page_info = f", Page {source.page_number}" if source.page_number else ""
        context_parts.append(
            f"[Source: {source.document_filename}, Chunk #{source.chunk_index}{page_info}]\n"
            f"{source.content}"
        )

    context_str = "\n\n---\n\n".join(context_parts)

    return f"""## Retrieved Document Context

{context_str}

---

## Question

{question}

## Answer"""


# ── LLM Service ──────────────────────────────────────────────────────


class DocumentSummarySchema(BaseModel):
    """Structured response schema for AI Document Summary."""
    executive_summary: str = Field(description="Executive summary of the document, 1-2 paragraphs.")
    key_topics: list[str] = Field(description="Key topics covered in the document.")
    important_findings: list[str] = Field(description="Most important findings or facts in the document.")
    action_items: list[str] = Field(description="Action items, recommendations, or next steps in the document.")
    frequently_mentioned_terms: list[str] = Field(description="Key terms or concepts frequently mentioned in the document.")


class LLMService:
    """Gemini 2.5 Flash LLM service for RAG-based document Q&A and summary.

    Supports custom prompt templates, streaming SSE responses, configurable
    temperatures/token limits, and robust retry logic.
    """

    def __init__(self) -> None:
        """Initialize the LLM service."""
        settings = get_settings()
        self.model_name = settings.gemini_model
        self.client = genai.Client(api_key=settings.gemini_api_key)
        logger.info("LLM service initialized", model=self.model_name)

    def _run_with_retry(self, api_func: Any, *args: Any, **kwargs: Any) -> Any:
        """Execute a Google GenAI API function with exponential backoff retries.

        Args:
            api_func: The Gemini client API function (e.g. generate_content).
            *args: Positional arguments for the API function.
            **kwargs: Keyword arguments for the API function.

        Returns:
            The API call response.

        Raises:
            LLMRateLimitError: If rate limits (429) persist.
            LLMConnectionError: If connection errors (500/503) persist.
            LLMError: For other general SDK failures.
        """
        retries = 3
        delay = 1.0
        backoff_factor = 2.0

        for attempt in range(retries + 1):
            try:
                return api_func(*args, **kwargs)
            except Exception as e:
                err_str = str(e).lower()
                is_rate_limit = (
                    "429" in err_str
                    or "resource exhausted" in err_str
                    or "quota" in err_str
                )
                is_connection = (
                    "connection" in err_str
                    or "timeout" in err_str
                    or "503" in err_str
                    or "500" in err_str
                    or "unavailable" in err_str
                )

                if (is_rate_limit or is_connection) and attempt < retries:
                    logger.warning(
                        "Google GenAI API transient error. Retrying...",
                        attempt=attempt + 1,
                        max_retries=retries,
                        delay=delay,
                        error=str(e),
                    )
                    time.sleep(delay)
                    delay *= backoff_factor
                else:
                    if is_rate_limit:
                        raise LLMRateLimitError(
                            f"Rate limit exceeded: {str(e)}"
                        ) from e
                    elif is_connection:
                        raise LLMConnectionError(
                            f"Connection or transient error: {str(e)}"
                        ) from e
                    else:
                        raise LLMError(f"LLM call failed: {str(e)}") from e

    async def query_stream(
        self,
        question: str,
        sources: List[SourceChunk],
        system_instruction: Optional[str] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream Gemini response token-by-token as Server-Sent Events JSON.

        Yields raw strings (JSON-encoded StreamChunk dicts).

        Args:
            question: The question to answer.
            sources: List of SourceChunk context elements.
            system_instruction: Optional custom prompt templates / system
              instructions.
            temperature: Optional custom sampling temperature (0.0 to 2.0).
            max_output_tokens: Optional max output tokens parameter.

        Yields:
            Server-Sent Event formatted SSE strings.
        """
        if not sources:
            error_chunk = StreamChunk(
                type="error",
                error="No relevant context found in your documents for this question.",
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"
            return

        prompt = _build_rag_prompt(question, sources)

        # Emit sources first
        sources_chunk = StreamChunk(type="sources", sources=sources)
        yield f"data: {sources_chunk.model_dump_json()}\n\n"

        sys_prompt = system_instruction or RAG_SYSTEM_PROMPT
        temp = temperature if temperature is not None else 0.2
        max_tokens = max_output_tokens or 4096

        try:
            # Stream from Gemini with retry wrapper
            response = self._run_with_retry(
                self.client.models.generate_content_stream,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=temp,
                    max_output_tokens=max_tokens,
                ),
            )

            for chunk in response:
                if chunk.text:
                    token_chunk = StreamChunk(type="token", content=chunk.text)
                    yield f"data: {token_chunk.model_dump_json()}\n\n"

            # Completion signal
            done_chunk = StreamChunk(type="done")
            yield f"data: {done_chunk.model_dump_json()}\n\n"

        except Exception as e:
            logger.error("Gemini streaming error", error=str(e))
            error_chunk = StreamChunk(type="error", error=str(e))
            yield f"data: {error_chunk.model_dump_json()}\n\n"

    async def query(
        self,
        question: str,
        sources: List[SourceChunk],
        system_instruction: Optional[str] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> QueryResponse:
        """Non-streaming RAG query — returns complete response at once.

        Args:
            question: The question to answer.
            sources: List of SourceChunk context elements.
            system_instruction: Optional custom system instructions.
            temperature: Optional custom sampling temperature.
            max_output_tokens: Optional custom max output token size.

        Returns:
            The mapped QueryResponse object.

        Raises:
            LLMError: If API execution fails.
        """
        start_time = time.time()

        if not sources:
            return QueryResponse(
                question=question,
                answer="I could not find relevant information in your documents to answer this question.",
                sources=[],
                model_used=self.model_name,
                processing_time_ms=round((time.time() - start_time) * 1000, 2),
            )

        prompt = _build_rag_prompt(question, sources)
        sys_prompt = system_instruction or RAG_SYSTEM_PROMPT
        temp = temperature if temperature is not None else 0.2
        max_tokens = max_output_tokens or 4096

        try:
            response = self._run_with_retry(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=temp,
                    max_output_tokens=max_tokens,
                ),
            )

            answer = response.text or "Unable to generate a response."
            tokens_used = None
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens_used = response.usage_metadata.total_token_count

        except Exception as e:
            logger.error("Gemini query error", error=str(e))
            raise

        processing_time = round((time.time() - start_time) * 1000, 2)

        return QueryResponse(
            question=question,
            answer=answer,
            sources=sources,
            model_used=self.model_name,
            tokens_used=tokens_used,
            processing_time_ms=processing_time,
        )

    async def generate_summary(
        self,
        document_content: str,
        system_instruction: Optional[str] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> str:
        """Generate a concise executive summary of a document's content.

        Args:
            document_content: The text content of the document.
            system_instruction: Optional custom prompt instructing the model how
              to summarize.
            temperature: Optional sampling temperature (0.0 to 2.0). Defaults to
              0.3.
            max_output_tokens: Optional token limit for the summary. Defaults to
              2048.

        Returns:
            The generated executive summary string.

        Raises:
            LLMError: If summary generation fails.
        """
        logger.info(
            "Generating executive summary for document",
            content_length=len(document_content),
        )

        default_summary_instruction = (
            "You are DocuMind AI, a senior executive document analyst. "
            "Generate a clear, high-level executive summary of the provided document. "
            "Highlight key objectives, main arguments, key findings, and critical recommendations. "
            "Structure the summary with professional headings and bullet points using markdown."
        )

        sys_prompt = system_instruction or default_summary_instruction
        temp = temperature if temperature is not None else 0.3
        max_tokens = max_output_tokens or 2048

        prompt = f"Please summarize the following document:\n\n{document_content}"

        try:
            response = self._run_with_retry(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=temp,
                    max_output_tokens=max_tokens,
                ),
            )
            return response.text or "Unable to generate summary."
        except Exception as e:
            logger.error("Failed to generate document summary", error=str(e))
            raise

    async def generate_structured_summary(
        self,
        document_content: str,
    ) -> DocumentSummarySchema:
        """Generate a structured summary of the document (executive summary, topics, etc.) using Gemini.

        Args:
            document_content: The text content of the document.

        Returns:
            The generated DocumentSummarySchema containing executive summary, key topics, etc.
        """
        logger.info(
            "Generating structured AI summary for document",
            content_length=len(document_content),
        )

        prompt = (
            "Analyze the following document and extract a structured AI Summary. "
            "Your output must contain:\n"
            "1. An executive summary (around 1-2 paragraphs of professional text).\n"
            "2. A list of key topics covered.\n"
            "3. A list of the most important findings or facts in the document.\n"
            "4. A list of action items, recommendations, or next steps found in the document.\n"
            "5. A list of key terms or concepts frequently mentioned in the document.\n\n"
            f"Document Content:\n{document_content}"
        )

        try:
            response = self._run_with_retry(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DocumentSummarySchema,
                    temperature=0.2,
                ),
            )
            data = json.loads(response.text)
            return DocumentSummarySchema(**data)
        except Exception as e:
            logger.error("Failed to generate structured document summary via Gemini", error=str(e))
            # Safe fallback
            return DocumentSummarySchema(
                executive_summary="Summary generation failed due to a system error.",
                key_topics=["Summarization error"],
                important_findings=["An error occurred while compiling the summary."],
                action_items=[],
                frequently_mentioned_terms=[]
            )

    async def generate_research_analysis(
        self,
        document_content: str,
    ) -> ResearchAnalysisSchema:
        """Generate structured scientific research paper analysis (methodology, results, etc.) using Gemini.

        Args:
            document_content: The text content of the research paper.

        Returns:
            The generated ResearchAnalysisSchema object.
        """
        logger.info(
            "Generating structured Research Paper analysis via Gemini",
            content_length=len(document_content),
        )

        prompt = (
            "You are a scientific peer reviewer. Carefully analyze the following research paper "
            "and extract a structured analysis. Fill out all properties of the schema accurately:\n"
            "- title: The paper's title.\n"
            "- authors: Full author list, formatted as text.\n"
            "- abstract: Complete abstract text.\n"
            "- keywords: Key search terms.\n"
            "- methodology: Exact methodology, math structures, algorithms, or approaches used.\n"
            "- dataset: Specific dataset names and sources used, if any (or 'N/A').\n"
            "- sample_size: Detailed sample size information, data points count (or 'N/A').\n"
            "- models_used: Specific models, network structures, or baselines referenced.\n"
            "- evaluation_metrics: Metrics used for benchmarking (e.g., F1, Accuracy, BLEU).\n"
            "- results: Exact numbers, findings, and statements of performance.\n"
            "- limitations: Detailed limitations, constraints, or biases.\n"
            "- future_work: Specific suggested future directions.\n\n"
            f"Research Paper Content:\n{document_content}"
        )

        try:
            response = self._run_with_retry(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ResearchAnalysisSchema,
                    temperature=0.1,
                ),
            )
            data = json.loads(response.text)
            return ResearchAnalysisSchema(**data)
        except Exception as e:
            logger.error("Failed to generate structured research analysis via Gemini", error=str(e))
            # Safe fallback
            return ResearchAnalysisSchema(
                title="Research Analysis Error",
                authors="System Error",
                abstract="Unable to compile paper analysis because of an internal model parsing error.",
                keywords=["Error"],
                methodology="An error occurred while analyzing the methodology.",
                dataset="N/A",
                sample_size="N/A",
                models_used=[],
                evaluation_metrics=[],
                results="Analysis failed.",
                limitations="Unable to parse limitations.",
                future_work="N/A"
            )


# Cached singleton LLM service
_llm_service_instance: Optional[LLMService] = None
_llm_lock = threading.Lock()


def get_llm_service() -> LLMService:
    """Get the cached singleton LLM service instance.

    Returns:
        The singleton instance of LLMService.
    """
    global _llm_service_instance
    if _llm_service_instance is None:
        with _llm_lock:
            if _llm_service_instance is None:
                _llm_service_instance = LLMService()
    return _llm_service_instance
