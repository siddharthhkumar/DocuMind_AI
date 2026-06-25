"""Tests for LLM Service."""

from unittest.mock import MagicMock, patch
import pytest

from app.models.query import SourceChunk
from app.services.llm_service import (
    LLMService,
    get_llm_service,
    LLMError,
    LLMRateLimitError,
)


@pytest.fixture(autouse=True)
def clear_caches():
    """Clear caches before and after each test."""
    from app.services.llm_service import _llm_service_instance
    with patch("app.services.llm_service._llm_lock"):
        import app.services.llm_service
        app.services.llm_service._llm_service_instance = None
    yield
    with patch("app.services.llm_service._llm_lock"):
        import app.services.llm_service
        app.services.llm_service._llm_service_instance = None


def test_singleton_llm():
    """Test get_llm_service singleton pattern."""
    svc1 = get_llm_service()
    svc2 = get_llm_service()
    assert svc1 is svc2


@pytest.mark.asyncio
async def test_llm_retry_on_transient_error():
    """Test LLM service retries on rate limits (429) and eventually succeeds."""
    svc = LLMService()
    
    mock_api = MagicMock()
    # Mock calls: raise Rate Limit twice, then succeed
    mock_api.side_effect = [
        Exception("Resource exhausted: 429 quota exceeded"),
        Exception("Resource exhausted: 429 quota exceeded"),
        MagicMock(text="Final answer after retries")
    ]
    
    # Speed up sleep backoff during tests
    with patch("time.sleep") as mock_sleep:
        res = svc._run_with_retry(mock_api, "arg1", kwarg1="val1")
        
        # Verify it slept twice and attempted 3 times
        assert mock_sleep.call_count == 2
        assert mock_api.call_count == 3
        assert res.text == "Final answer after retries"


@pytest.mark.asyncio
async def test_llm_rate_limit_failure():
    """Test that if rate limit persists, LLMRateLimitError is raised."""
    svc = LLMService()
    
    mock_api = MagicMock()
    mock_api.side_effect = Exception("Resource exhausted: 429 quota exceeded")
    
    with patch("time.sleep") as mock_sleep:
        with pytest.raises(LLMRateLimitError):
            svc._run_with_retry(mock_api)
        assert mock_api.call_count == 4  # Initial + 3 retries


@pytest.mark.asyncio
async def test_llm_general_failure():
    """Test that non-transient failures raise LLMError directly without retries."""
    svc = LLMService()
    
    mock_api = MagicMock()
    mock_api.side_effect = Exception("Invalid API Key: 403 Forbidden")
    
    with patch("time.sleep") as mock_sleep:
        with pytest.raises(LLMError) as exc_info:
            svc._run_with_retry(mock_api)
        
        assert mock_api.call_count == 1
        assert mock_sleep.call_count == 0
        assert "403" in str(exc_info.value)


@pytest.mark.asyncio
async def test_llm_query_param_pass_through():
    """Test custom prompt parameters propagate correctly into GenerateContentConfig."""
    svc = LLMService()
    
    mock_response = MagicMock(text="Paris")
    mock_response.usage_metadata.total_token_count = 10
    
    mock_generate = MagicMock(return_value=mock_response)
    svc.client.models.generate_content = mock_generate
    
    sources = [
        SourceChunk(
            document_id="doc-123",
            document_filename="test.txt",
            chunk_index=0,
            content="Context text",
            relevance_score=0.9,
        )
    ]
    
    res = await svc.query(
        question="What is the capital of France?",
        sources=sources,
        system_instruction="Custom Instruction Template",
        temperature=0.7,
        max_output_tokens=1000,
    )
    
    assert res.answer == "Paris"
    mock_generate.assert_called_once()
    
    # Extract config passed to API call
    called_config = mock_generate.call_args[1]["config"]
    assert called_config.system_instruction == "Custom Instruction Template"
    assert called_config.temperature == 0.7
    assert called_config.max_output_tokens == 1000


@pytest.mark.asyncio
async def test_llm_generate_summary():
    """Test summary generation method with custom templates."""
    svc = LLMService()
    
    mock_response = MagicMock(text="Executive summary results")
    mock_generate = MagicMock(return_value=mock_response)
    svc.client.models.generate_content = mock_generate
    
    summary = await svc.generate_summary(
        document_content="This is the full text document content to summarize.",
        system_instruction="Strict Summary Style",
        temperature=0.1,
        max_output_tokens=500,
    )
    
    assert summary == "Executive summary results"
    mock_generate.assert_called_once()
    
    called_contents = mock_generate.call_args[1]["contents"]
    assert "full text document" in called_contents
    
    called_config = mock_generate.call_args[1]["config"]
    assert called_config.system_instruction == "Strict Summary Style"
    assert called_config.temperature == 0.1
    assert called_config.max_output_tokens == 500
