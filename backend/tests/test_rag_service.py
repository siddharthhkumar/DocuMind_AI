"""Tests for RAG Service Orchestrator."""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.services.rag_service import (
    RAGService,
    get_rag_service,
    build_rag_prompt,
    RAGResponse,
)
from app.services.retriever import RetrievedChunk


@pytest.fixture(autouse=True)
def clear_caches():
    """Clear caches before and after each test."""
    from app.services.rag_service import _rag_service_instance
    with patch("app.services.rag_service._rag_lock"):
        import app.services.rag_service
        app.services.rag_service._rag_service_instance = None
    yield
    with patch("app.services.rag_service._rag_lock"):
        import app.services.rag_service
        app.services.rag_service._rag_service_instance = None


def test_singleton_rag():
    """Test get_rag_service singleton pattern."""
    mock_retriever = MagicMock()
    mock_llm = MagicMock()
    svc1 = get_rag_service(mock_retriever, mock_llm)
    svc2 = get_rag_service(mock_retriever, mock_llm)
    assert svc1 is svc2


def test_prompt_builder_without_history():
    """Test build_rag_prompt constructs the correct layout without history."""
    sources = [
        RetrievedChunk(
            document_name="file.txt",
            page_number=1,
            chunk_text="This is simple chunk text.",
            similarity_score=0.9,
        )
    ]
    prompt = build_rag_prompt(
        question="What is this?",
        sources=sources,
    )
    
    assert "Conversation History" not in prompt
    assert "file.txt" in prompt
    assert "Page 1" in prompt
    assert "This is simple chunk text." in prompt
    assert "What is this?" in prompt


def test_prompt_builder_with_history():
    """Test build_rag_prompt constructs the correct layout including chat history."""
    sources = [
        RetrievedChunk(
            document_name="file.txt",
            page_number=None,
            chunk_text="This is simple chunk text.",
            similarity_score=0.8,
        )
    ]
    history = [
        {"role": "user", "content": "Hello bot"},
        {"role": "assistant", "content": "Hello human"},
    ]
    prompt = build_rag_prompt(
        question="What is this?",
        sources=sources,
        history=history,
    )
    
    assert "## Conversation History" in prompt
    assert "User: Hello bot" in prompt
    assert "Assistant: Hello human" in prompt
    assert "This is simple chunk text." in prompt


@pytest.mark.asyncio
async def test_rag_query_orchestration():
    """Test that query method calls retriever, constructs prompt, calls LLM, and returns RAGResponse."""
    mock_retriever = MagicMock()
    mock_llm = MagicMock()
    mock_llm.model_name = "gemini-2.5-flash"
    
    # Mock retriever return value
    mock_sources = [
        RetrievedChunk(
            document_name="doc.pdf",
            page_number=3,
            chunk_text="Important document text here.",
            similarity_score=0.95,
        )
    ]
    mock_retriever.retrieve = AsyncMock(return_value=mock_sources)
    
    # Mock LLM API response return value
    mock_llm_response = MagicMock(text="This is the generated grounded answer.")
    mock_llm._run_with_retry = MagicMock(return_value=mock_llm_response)
    
    rag_service = RAGService(retriever=mock_retriever, llm=mock_llm)
    
    res = await rag_service.query(
        question="How does this work?",
        top_k=2,
        document_ids=["doc-xyz"],
        history=[{"role": "user", "content": "init"}],
        temperature=0.5,
        max_output_tokens=1000,
    )
    
    # 1. Assert Retriever was called
    mock_retriever.retrieve.assert_called_once_with(
        question="How does this work?",
        top_k=2,
        document_ids=["doc-xyz"],
    )
    
    # 2. Assert LLM generate_content was called
    mock_llm._run_with_retry.assert_called_once()
    called_contents = mock_llm._run_with_retry.call_args[1]["contents"]
    assert "Important document text here." in called_contents
    assert "init" in called_contents
    
    # 3. Assert config
    called_config = mock_llm._run_with_retry.call_args[1]["config"]
    assert called_config.temperature == 0.5
    assert called_config.max_output_tokens == 1000
    
    # 4. Assert response payload
    assert isinstance(res, RAGResponse)
    assert res.question == "How does this work?"
    assert res.answer == "This is the generated grounded answer."
    assert len(res.sources) == 1
    assert res.sources[0].document_name == "doc.pdf"
    assert res.model_used == "gemini-2.5-flash"
    assert res.processing_time_ms > 0
