"""Tests for Retriever Service."""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.models.query import SourceChunk
from app.services.retriever import (
    RetrieverService,
    get_retriever_service,
    RetrievedChunk,
)


@pytest.fixture(autouse=True)
def clear_caches():
    """Clear caches before and after each test."""
    from app.services.retriever import _retriever_service_instance
    global _retriever_service_instance
    with patch("app.services.retriever._retriever_lock"):
        import app.services.retriever
        app.services.retriever._retriever_service_instance = None
    yield
    with patch("app.services.retriever._retriever_lock"):
        import app.services.retriever
        app.services.retriever._retriever_service_instance = None


def test_singleton_retriever():
    """Test get_retriever_service singleton property."""
    mock_vs = MagicMock()
    svc1 = get_retriever_service(mock_vs)
    svc2 = get_retriever_service(mock_vs)
    assert svc1 is svc2


@pytest.mark.asyncio
async def test_retrieve_mapping():
    """Test retriever maps VectorStore query results to RetrievedChunk structures correctly."""
    mock_vs = MagicMock()
    
    mock_sources = [
        SourceChunk(
            document_id="doc-123",
            document_filename="sample.pdf",
            chunk_index=0,
            content="This is sample content.",
            relevance_score=0.92,
            page_number=5,
        )
    ]
    mock_vs.query = AsyncMock(return_value=mock_sources)
    
    retriever = RetrieverService(vector_store=mock_vs)
    
    results = await retriever.retrieve(
        question="Find sample content",
        top_k=3,
        document_ids=["doc-123"],
    )
    
    # Assert query delegation
    mock_vs.query.assert_called_once_with(
        query_text="Find sample content",
        top_k=3,
        document_ids=["doc-123"],
        collection_name=None,
        where=None,
    )
    
    # Assert result structure mapping
    assert len(results) == 1
    chunk = results[0]
    assert isinstance(chunk, RetrievedChunk)
    assert chunk.document_name == "sample.pdf"
    assert chunk.page_number == 5
    assert chunk.chunk_text == "This is sample content."
    assert chunk.similarity_score == 0.92


@pytest.mark.asyncio
async def test_retrieve_exception_propagation():
    """Test that retriever propagates exceptions raised by the vector store."""
    mock_vs = MagicMock()
    mock_vs.query.side_effect = RuntimeError("Chroma query failed")
    
    retriever = RetrieverService(vector_store=mock_vs)
    
    with pytest.raises(RuntimeError) as exc_info:
        await retriever.retrieve("Any question")
        
    assert "Chroma query failed" in str(exc_info.value)
