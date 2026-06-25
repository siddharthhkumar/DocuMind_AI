"""Unit tests for Research Paper Analysis endpoints and database operations."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models.research import ResearchAnalysisSchema, ResearchAnalysisResponse
from app.services.research_analysis import get_research_analysis, store_research_analysis

app = create_app()
client = TestClient(app)


@pytest.fixture
def mock_registry():
    """Mock document registry with a test paper."""
    return {
        "paper-1": MagicMock(
            id="paper-1",
            filename="paper-1_attention.pdf",
            original_filename="attention.pdf",
            status="ready",
        )
    }


# ── Database Operations Tests ─────────────────────────────────────────


@pytest.mark.asyncio
@patch("app.services.research_analysis.AsyncSessionLocal")
async def test_store_and_get_research_analysis(mock_session_local):
    """Test storing and retrieving research analysis metadata."""
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    # Mock select results (first None, then return mock db row)
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_execute_result

    test_schema = ResearchAnalysisSchema(
        title="Attention Is All You Need",
        authors="Vaswani et al.",
        abstract="We propose a new simple network architecture, the Transformer...",
        keywords=["attention", "transformer", "nlp"],
        methodology="Self-attention mechanism stacked layers",
        dataset="WMT-2014 English-to-German",
        sample_size="37.5M sentences",
        models_used=["Transformer-Base", "Transformer-Big"],
        evaluation_metrics=["BLEU score", "Training FLOPs"],
        results="Transformer-Big achieves state-of-the-art BLEU score of 28.4",
        limitations="Quadratic computational complexity with sequence length",
        future_work="Apply attention to other modalities like image and video",
    )

    # 1. Test Store Analysis
    await store_research_analysis("paper-1", test_schema)
    assert mock_session.add.call_count == 1
    mock_session.commit.assert_called_once()

    # 2. Test Get Analysis
    mock_db_row = MagicMock()
    mock_db_row.document_id = "paper-1"
    mock_db_row.title = "Attention Is All You Need"
    mock_db_row.authors = "Vaswani et al."
    mock_db_row.abstract = "We propose a new simple network architecture, the Transformer..."
    mock_db_row.keywords = '["attention", "transformer", "nlp"]'
    mock_db_row.methodology = "Self-attention mechanism stacked layers"
    mock_db_row.dataset = "WMT-2014 English-to-German"
    mock_db_row.sample_size = "37.5M sentences"
    mock_db_row.models_used = '["Transformer-Base", "Transformer-Big"]'
    mock_db_row.evaluation_metrics = '["BLEU score", "Training FLOPs"]'
    mock_db_row.results = "Transformer-Big achieves state-of-the-art BLEU score of 28.4"
    mock_db_row.limitations = "Quadratic computational complexity with sequence length"
    mock_db_row.future_work = "Apply attention to other modalities like image and video"
    mock_db_row.analyzed_at = datetime.now(timezone.utc)

    mock_execute_result.scalar_one_or_none.return_value = mock_db_row

    res = await get_research_analysis("paper-1")
    assert res is not None
    assert res.title == "Attention Is All You Need"
    assert res.keywords == ["attention", "transformer", "nlp"]
    assert res.models_used == ["Transformer-Base", "Transformer-Big"]


# ── API Endpoint Tests ────────────────────────────────────────────────


@patch("app.api.v1.research._get_registry")
@patch("app.api.v1.research.get_research_analysis")
def test_get_paper_analysis_api(mock_get_analysis, mock_get_registry, mock_registry):
    """Test GET /api/v1/research/{document_id} endpoint."""
    mock_get_registry.return_value = mock_registry

    # Mock DB response
    mock_get_analysis.return_value = ResearchAnalysisResponse(
        document_id="paper-1",
        title="Attention Is All You Need",
        authors="Vaswani et al.",
        abstract="We propose a new simple network architecture...",
        keywords=["attention", "transformer"],
        methodology="Transformer self-attention",
        dataset="WMT-2014",
        sample_size="37.5M",
        models_used=["Transformer"],
        evaluation_metrics=["BLEU"],
        results="SOTA results",
        limitations="Quadratic complexity",
        future_work="Images/Video",
        analyzed_at=datetime.now(timezone.utc),
    )

    # Make request
    response = client.get("/api/v1/research/paper-1")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Attention Is All You Need"
    assert data["keywords"] == ["attention", "transformer"]

    # Test 404 for unanalyzed paper
    mock_get_analysis.return_value = None
    response = client.get("/api/v1/research/paper-1")
    assert response.status_code == 404


@patch("app.api.v1.research._get_registry")
@patch("app.api.v1.research.DocumentProcessorService")
@patch("app.api.v1.research.get_llm_service")
@patch("app.api.v1.research.store_research_analysis")
@patch("app.api.v1.research.get_research_analysis")
@patch("app.api.v1.research.Path.exists")
def test_analyze_paper_api(
    mock_path_exists,
    mock_get_analysis,
    mock_store_analysis,
    mock_get_llm_service,
    mock_doc_processor,
    mock_get_registry,
    mock_registry,
):
    """Test POST /api/v1/research/{document_id}/analyze endpoint."""
    mock_get_registry.return_value = mock_registry
    mock_path_exists.return_value = True

    # Mock document text extraction
    mock_processor_instance = MagicMock()
    mock_chunk = MagicMock(content="Attention paper full text content")
    mock_processor_instance.process_file = AsyncMock(return_value=[mock_chunk])
    mock_doc_processor.return_value = mock_processor_instance

    # Mock Gemini structured review generation
    mock_llm_instance = AsyncMock()
    mock_extracted = ResearchAnalysisSchema(
        title="Attention Is All You Need",
        authors="Vaswani et al.",
        abstract="We propose a new simple network...",
        keywords=["attention", "transformer"],
        methodology="Self-attention layers",
        dataset="WMT-2014",
        sample_size="37.5M",
        models_used=["Transformer"],
        evaluation_metrics=["BLEU"],
        results="28.4 BLEU",
        limitations="Quadratic scaling",
        future_work="Multi-modal",
    )
    mock_llm_instance.generate_research_analysis = AsyncMock(return_value=mock_extracted)
    mock_get_llm_service.return_value = mock_llm_instance

    # Mock DB return after save
    mock_get_analysis.return_value = ResearchAnalysisResponse(
        document_id="paper-1",
        title="Attention Is All You Need",
        authors="Vaswani et al.",
        abstract="We propose a new simple network...",
        keywords=["attention", "transformer"],
        methodology="Self-attention layers",
        dataset="WMT-2014",
        sample_size="37.5M",
        models_used=["Transformer"],
        evaluation_metrics=["BLEU"],
        results="28.4 BLEU",
        limitations="Quadratic scaling",
        future_work="Multi-modal",
        analyzed_at=datetime.now(timezone.utc),
    )

    # Make request
    response = client.post("/api/v1/research/paper-1/analyze")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Attention Is All You Need"
    assert data["results"] == "28.4 BLEU"
    assert mock_llm_instance.generate_research_analysis.call_count == 1
    assert mock_store_analysis.call_count == 1
