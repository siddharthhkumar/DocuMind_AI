"""
Tests for Query (RAG) API
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.query import SourceChunk

client = TestClient(app)

MOCK_SOURCES = [
    SourceChunk(
        document_id="doc-123",
        document_filename="test.pdf",
        chunk_index=0,
        content="The capital of France is Paris.",
        relevance_score=0.95,
        page_number=1,
    )
]


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test_key_12345")
    monkeypatch.setenv("CHROMA_PERSIST_DIR", "./test_chroma")
    monkeypatch.setenv("UPLOAD_DIR", "./test_uploads")


def test_query_no_stream():
    """Non-streaming query returns complete response."""
    mock_response = MagicMock()
    mock_response.question = "What is the capital of France?"
    mock_response.answer = "The capital of France is Paris."
    mock_response.sources = MOCK_SOURCES
    mock_response.model_used = "gemini-2.5-flash"
    mock_response.processing_time_ms = 500.0
    mock_response.tokens_used = 100

    with (
        patch("app.api.v1.query.get_vector_store") as mock_vs,
        patch("app.api.v1.query.get_llm_service") as mock_llm,
    ):
        mock_vs.return_value.query = AsyncMock(return_value=MOCK_SOURCES)
        mock_vs.return_value.get_all_document_ids = AsyncMock(return_value=["doc-123"])
        mock_llm.return_value.query = AsyncMock(return_value=mock_response)

        response = client.post(
            "/api/v1/query",
            json={
                "question": "What is the capital of France?",
                "stream": False,
            },
        )

    assert response.status_code == 200


def test_query_empty_question():
    """Empty question returns validation error."""
    response = client.post(
        "/api/v1/query",
        json={"question": ""},
    )
    assert response.status_code == 422


def test_query_invalid_document_ids():
    """Query with invalid document IDs returns 400."""
    with patch("app.api.v1.query.get_vector_store") as mock_vs:
        mock_vs.return_value.get_all_document_ids = AsyncMock(return_value=[])
        mock_vs.return_value.query = AsyncMock(return_value=[])

        response = client.post(
            "/api/v1/query",
            json={
                "question": "What is this?",
                "document_ids": ["nonexistent-id"],
                "stream": False,
            },
        )
    assert response.status_code == 400
