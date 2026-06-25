"""Tests for Document Metadata Service."""

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.services.document_metadata import (
    ExtractedDocumentMetadata,
    detect_text_language,
    extract_metadata,
    store_metadata,
    get_metadata,
)


def test_language_detector_heuristic():
    """Test detect_text_language heuristic works on simple texts."""
    # English stop words
    assert detect_text_language("the quick brown fox jumped and ran to the forest is that it") == "en"
    # Spanish stop words
    assert detect_text_language("el zorro marron salto y corrio en el bosque de los arboles") == "es"
    # German stop words
    assert detect_text_language("der schnelle braune fuchs sprang und lief in den wald zu den baumen") == "de"
    # French stop words
    assert detect_text_language("le renard brun sauta et courut dans la foret est un de les") == "fr"
    # Default fallback
    assert detect_text_language("unknown text without stop words") == "en"


def test_extract_metadata_txt(tmp_path):
    """Test extract_metadata parses TXT files and populates file size/timestamp."""
    txt_file = tmp_path / "sample.txt"
    txt_file.write_text("the quick and brown fox to in", encoding="utf-8")
    
    meta = extract_metadata(txt_file, "doc-txt-123")
    assert isinstance(meta, ExtractedDocumentMetadata)
    assert meta.document_id == "doc-txt-123"
    assert meta.title == "sample.txt"
    assert meta.page_count == 1
    assert meta.language == "en"
    assert meta.file_size > 0
    assert isinstance(meta.upload_timestamp, datetime)


@patch("fitz.open")
def test_extract_metadata_pdf(mock_fitz_open, tmp_path):
    """Test extract_metadata queries PyMuPDF and reads PDF metadata properties."""
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_text("%PDF-1.4 mock content", encoding="utf-8")
    
    # Setup mock fitz document
    mock_doc = MagicMock()
    mock_doc.page_count = 42
    mock_doc.metadata = {
        "title": "Supervised Learning Guide",
        "author": "Dr. AI Analyst",
        "subject": "Deep Learning Tutorial",
        "keywords": "AI, ML, Neural Networks",
        "language": "en",
    }
    mock_fitz_open.return_value = mock_doc
    
    meta = extract_metadata(pdf_file, "doc-pdf-456")
    
    mock_fitz_open.assert_called_once_with(str(pdf_file))
    assert meta.title == "Supervised Learning Guide"
    assert meta.author == "Dr. AI Analyst"
    assert meta.subject == "Deep Learning Tutorial"
    assert meta.keywords == "AI, ML, Neural Networks"
    assert meta.page_count == 42
    assert meta.language == "en"


@patch("docx.Document")
def test_extract_metadata_docx(mock_docx, tmp_path):
    """Test extract_metadata queries python-docx core properties."""
    docx_file = tmp_path / "sample.docx"
    docx_file.write_text("docx mock zip content", encoding="utf-8")
    
    # Setup mock docx properties
    mock_doc = MagicMock()
    mock_properties = MagicMock()
    mock_properties.title = "Sales Report Q3"
    mock_properties.author = "Business Exec"
    mock_properties.subject = "Financials"
    mock_properties.keywords = "Profit, Revenue, Growth"
    mock_properties.language = "es"
    
    mock_doc.core_properties = mock_properties
    mock_docx.return_value = mock_doc
    
    meta = extract_metadata(docx_file, "doc-docx-789")
    
    mock_docx.assert_called_once_with(str(docx_file))
    assert meta.title == "Sales Report Q3"
    assert meta.author == "Business Exec"
    assert meta.subject == "Financials"
    assert meta.keywords == "Profit, Revenue, Growth"
    assert meta.page_count == 1
    assert meta.language == "es"


@pytest.mark.asyncio
@patch("app.services.document_metadata.AsyncSessionLocal")
async def test_store_and_get_db_metadata(mock_session_local):
    """Test store_metadata and get_metadata query/insert transactions inside database session."""
    # Setup mock session context
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session
    
    # Mock database select result (None at first)
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_execute_result
    
    test_meta = ExtractedDocumentMetadata(
        document_id="doc-db-1",
        title="DB Document Title",
        author="DB Author",
        subject="DB Subject",
        keywords="DB Keywords",
        page_count=5,
        language="de",
        file_size=1024,
        upload_timestamp=datetime.now(timezone.utc),
    )
    
    # 1. Test Store Metadata (Insert)
    await store_metadata(test_meta)
    
    # Assert session executed and committed
    assert mock_session.add.call_count == 1
    mock_session.commit.assert_called_once()
    
    # 2. Test Get Metadata
    # Set select result to return a mock DB object
    mock_db_object = MagicMock()
    mock_db_object.document_id = "doc-db-1"
    mock_db_object.title = "DB Document Title"
    mock_db_object.author = "DB Author"
    mock_db_object.subject = "DB Subject"
    mock_db_object.keywords = "DB Keywords"
    mock_db_object.page_count = 5
    mock_db_object.language = "de"
    mock_db_object.file_size = 1024
    mock_db_object.upload_timestamp = datetime.now(timezone.utc)
    
    mock_execute_result.scalar_one_or_none.return_value = mock_db_object
    
    res = await get_metadata("doc-db-1")
    assert res is not None
    assert res.document_id == "doc-db-1"
    assert res.title == "DB Document Title"
    assert res.page_count == 5


@pytest.mark.asyncio
@patch("app.services.document_metadata.AsyncSessionLocal")
async def test_delete_db_metadata(mock_session_local):
    """Test delete_metadata deletes document metadata records from the database session."""
    mock_session = AsyncMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    mock_db_object = MagicMock()
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = mock_db_object
    mock_session.execute.return_value = mock_execute_result

    from app.services.document_metadata import delete_metadata
    await delete_metadata("doc-db-1")

    mock_session.delete.assert_called_once_with(mock_db_object)
    mock_session.commit.assert_called_once()
