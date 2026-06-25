"""
Tests for Chat API endpoint (POST /chat).
"""

import io
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.chat import extract_citations
from app.main import app
from app.services.retriever import RetrievedChunk

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    """Set required environment variables for testing."""
    monkeypatch.setenv("GEMINI_API_KEY", "test_key_12345")
    monkeypatch.setenv("CHROMA_PERSIST_DIR", "./test_chroma")
    monkeypatch.setenv("UPLOAD_DIR", "./test_uploads")


def test_extract_citations_utility():
    """Verify that extract_citations correctly parses multiple reference patterns."""
    sources = [
        RetrievedChunk(
            document_name="doc1.pdf",
            page_number=1,
            chunk_text="First chunk context text.",
            similarity_score=0.9,
        ),
        RetrievedChunk(
            document_name="doc2.pdf",
            page_number=3,
            chunk_text="Second chunk context text.",
            similarity_score=0.85,
        ),
    ]

    # Test [Source X] format
    answer_1 = "This is a fact [Source 1], and another fact [Source 2]."
    citations_1 = extract_citations(answer_1, sources)
    assert len(citations_1) == 2
    assert citations_1[0]["source_label"] == "[Source 1]"
    assert citations_1[0]["document_name"] == "doc1.pdf"
    assert citations_1[0]["page_number"] == 1
    assert citations_1[1]["source_label"] == "[Source 2]"
    assert citations_1[1]["document_name"] == "doc2.pdf"

    # Test Source X format
    answer_2 = "According to Source 1, this happens. Also Source 2 mentions it."
    citations_2 = extract_citations(answer_2, sources)
    assert len(citations_2) == 2
    assert citations_2[0]["source_label"] == "[Source 1]"
    assert citations_2[1]["source_label"] == "[Source 2]"

    # Test invalid index
    answer_3 = "This cites an out of bounds [Source 3]."
    citations_3 = extract_citations(answer_3, sources)
    assert len(citations_3) == 0


def test_chat_non_streaming_success():
    """Verify POST /chat in non-streaming mode returns expected fields."""
    mock_sources = [
        RetrievedChunk(
            document_name="guide.pdf",
            page_number=2,
            chunk_text="Guidance text about RAG.",
            similarity_score=0.92,
        )
    ]

    mock_gemini_resp = MagicMock()
    mock_gemini_resp.text = "This is the answer from Gemini [Source 1]."

    with (
        patch(
            "app.services.retriever.RetrieverService.retrieve",
            new_callable=AsyncMock,
            return_value=mock_sources,
        ) as mock_retrieve,
        patch(
            "app.services.llm_service.LLMService._run_with_retry",
            return_value=mock_gemini_resp,
        ) as mock_run_llm,
    ):
        response = client.post(
            "/chat",
            json={
                "question": "What is RAG?",
                "history": [{"role": "user", "content": "hello"}],
                "stream": False,
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "citations" in data
    assert "sources" in data
    assert "response_time" in data
    assert data["answer"] == "This is the answer from Gemini [Source 1]."
    assert len(data["citations"]) == 1
    assert data["citations"][0]["source_label"] == "[Source 1]"
    assert data["citations"][0]["document_name"] == "guide.pdf"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["document_name"] == "guide.pdf"
    assert data["response_time"] >= 0.0


def test_chat_streaming_success():
    """Verify POST /chat with stream=True yields correct SSE chunks."""
    mock_sources = [
        RetrievedChunk(
            document_name="guide.pdf",
            page_number=2,
            chunk_text="Guidance text about RAG.",
            similarity_score=0.92,
        )
    ]

    # Mock Gemini stream iterator
    mock_chunk_1 = MagicMock()
    mock_chunk_1.text = "RAG is "
    mock_chunk_2 = MagicMock()
    mock_chunk_2.text = "retrieval augmented [Source 1]."

    mock_stream_generator = [mock_chunk_1, mock_chunk_2]

    with (
        patch(
            "app.services.retriever.RetrieverService.retrieve",
            new_callable=AsyncMock,
            return_value=mock_sources,
        ),
        patch(
            "app.services.llm_service.LLMService._run_with_retry",
            return_value=mock_stream_generator,
        ),
    ):
        response = client.post(
            "/chat",
            json={"question": "Explain RAG", "stream": True},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    # Read SSE events from stream
    events = []
    for line in response.iter_lines():
        if isinstance(line, bytes):
            line_str = line.decode("utf-8")
        else:
            line_str = line
        if line_str.startswith("data: "):
            events.append(json.loads(line_str[6:]))

    # Expect: sources first, then tokens, then citations, then done
    assert len(events) >= 5
    assert events[0]["type"] == "sources"
    assert len(events[0]["sources"]) == 1
    assert events[0]["sources"][0]["document_name"] == "guide.pdf"

    # Tokens
    assert events[1]["type"] == "token"
    assert events[1]["content"] == "RAG is "
    assert events[2]["type"] == "token"
    assert events[2]["content"] == "retrieval augmented [Source 1]."

    # Citations
    assert events[3]["type"] == "citations"
    assert len(events[3]["citations"]) == 1
    assert events[3]["citations"][0]["source_label"] == "[Source 1]"

    # Done
    assert events[4]["type"] == "done"
    assert events[4]["answer"] == "RAG is retrieval augmented [Source 1]."
    assert len(events[4]["citations"]) == 1
    assert events[4]["response_time"] >= 0.0


def test_chat_no_sources():
    """Verify chat endpoint when no sources are retrieved."""
    with patch(
        "app.services.retriever.RetrieverService.retrieve",
        new_callable=AsyncMock,
        return_value=[],
    ):
        response = client.post(
            "/chat",
            json={"question": "No sources test", "stream": False},
        )

    assert response.status_code == 200
    data = response.json()
    assert (
        data["answer"]
        == "I could not find relevant context in your documents to answer this question."
    )
    assert data["citations"] == []
    assert data["sources"] == []
    assert data["response_time"] >= 0.0
