"""
Tests for Document Upload & Management API
"""

import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_env(monkeypatch):
    """Set required environment variables for testing."""
    monkeypatch.setenv("GEMINI_API_KEY", "test_key_12345")
    monkeypatch.setenv("CHROMA_PERSIST_DIR", "./test_chroma")
    monkeypatch.setenv("UPLOAD_DIR", "./test_uploads")


def test_health_check():
    """Health endpoint returns 200 with correct structure."""
    with patch("app.services.vector_store.get_vector_store") as mock_vs:
        mock_vs.return_value.total_chunks = 0
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "services" in data


def test_list_documents_empty():
    """List endpoint returns empty list initially."""
    with patch("app.api.v1.documents._get_registry", return_value={}):
        response = client.get("/api/v1/documents")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["documents"] == []


def test_upload_document_invalid_type():
    """Uploading unsupported file type returns 400."""
    file_content = b"fake executable content"
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("malware.exe", io.BytesIO(file_content), "application/octet-stream")},
    )
    assert response.status_code == 400


def test_upload_document_success():
    """Successful PDF upload returns 201 with document metadata."""
    fake_pdf = b"%PDF-1.4 fake pdf content for testing"

    with (
        patch("app.api.v1.documents._save_registry"),
        patch("app.api.v1.documents._get_registry", return_value={}),
        patch("aiofiles.open", MagicMock()),
        patch("app.api.v1.documents._process_document_background", new_callable=AsyncMock),
    ):
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("test_doc.pdf", io.BytesIO(fake_pdf), "application/pdf")},
            data={"title": "Test Document"},
        )

    assert response.status_code == 201
    data = response.json()
    assert "document" in data
    assert data["document"]["original_filename"] == "test_doc.pdf"
    assert data["document"]["status"] == "processing"


def test_get_document_not_found():
    """Getting non-existent document returns 404."""
    with patch("app.api.v1.documents._get_registry", return_value={}):
        response = client.get("/api/v1/documents/nonexistent-id")
    assert response.status_code == 404


def test_delete_document_not_found():
    """Deleting non-existent document returns 404."""
    with patch("app.api.v1.documents._get_registry", return_value={}):
        response = client.delete("/api/v1/documents/nonexistent-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_extract_pdf_pypdfloader():
    """Test PDF text extraction utilizing PyPDFLoader."""
    from app.services.document_processor import DocumentProcessorService
    from pathlib import Path

    mock_doc1 = MagicMock()
    mock_doc1.page_content = "Page 1 content extracted by PyPDFLoader"
    mock_doc1.metadata = {"page": 0}

    mock_doc2 = MagicMock()
    mock_doc2.page_content = "Page 2 content extracted by PyPDFLoader"
    mock_doc2.metadata = {"page": 1}

    mock_loader = MagicMock()
    mock_loader.load.return_value = [mock_doc1, mock_doc2]

    processor = DocumentProcessorService()

    with patch("langchain_community.document_loaders.PyPDFLoader", return_value=mock_loader) as mock_pypdf_class:
        pages = await processor._extract_pdf(Path("dummy.pdf"))

    mock_pypdf_class.assert_called_once_with("dummy.pdf")
    assert len(pages) == 2
    assert pages[0]["text"] == "Page 1 content extracted by PyPDFLoader"
    assert pages[0]["page"] == 1
    assert pages[1]["text"] == "Page 2 content extracted by PyPDFLoader"
    assert pages[1]["page"] == 2


def test_upload_multiple_documents_success():
    """Successful upload of multiple PDFs returns 201 with list of documents."""
    fake_pdf = b"%PDF-1.4 fake pdf content"

    mock_extracted_meta = MagicMock()
    mock_extracted_meta.author = "Test Author"
    mock_extracted_meta.subject = "Test Subject"
    mock_extracted_meta.keywords = "Test Keywords"
    mock_extracted_meta.page_count = 5
    mock_extracted_meta.language = "en"
    mock_extracted_meta.file_size = len(fake_pdf)

    with (
        patch("app.api.v1.documents._save_registry"),
        patch("app.api.v1.documents._get_registry", return_value={}),
        patch("aiofiles.open", MagicMock()),
        patch("app.api.v1.documents._process_document_background", new_callable=AsyncMock),
        patch("app.services.document_metadata.extract_metadata", return_value=mock_extracted_meta),
        patch("app.services.document_metadata.store_metadata", new_callable=AsyncMock) as mock_store,
    ):
        response = client.post(
            "/api/v1/documents/upload",
            files=[
                ("file", ("doc1.pdf", io.BytesIO(fake_pdf), "application/pdf")),
                ("file", ("doc2.pdf", io.BytesIO(fake_pdf), "application/pdf")),
            ],
            data={"title": "Multi Upload"},
        )

    assert response.status_code == 201
    data = response.json()
    assert "document" in data
    assert "documents" in data
    assert len(data["documents"]) == 2
    assert data["documents"][0]["original_filename"] == "doc1.pdf"
    assert data["documents"][1]["original_filename"] == "doc2.pdf"
    assert mock_store.call_count == 2


def test_get_document_enriched_from_db():
    """Retrieving a document queries the DB metadata store and enriches output."""
    from app.models.document import DocumentMetadata, DocumentType, DocumentStatus
    from datetime import datetime, timezone

    doc_id = "test-doc-id-123"
    doc_meta = DocumentMetadata(
        id=doc_id,
        filename=f"{doc_id}_doc.pdf",
        original_filename="doc.pdf",
        document_type=DocumentType.PDF,
        title="Original Title",
        file_size_bytes=100,
        chunk_count=2,
        status=DocumentStatus.READY,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    mock_db_meta = MagicMock()
    mock_db_meta.author = "Database Author"
    mock_db_meta.subject = "Database Subject"
    mock_db_meta.keywords = "Db, Test"
    mock_db_meta.page_count = 10
    mock_db_meta.language = "es"

    with (
        patch("app.api.v1.documents._get_registry", return_value={doc_id: doc_meta}),
        patch("app.services.document_metadata.get_metadata", new_callable=AsyncMock, return_value=mock_db_meta) as mock_get,
    ):
        response = client.get(f"/api/v1/documents/{doc_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == doc_id
    assert data["author"] == "Database Author"
    assert data["subject"] == "Database Subject"
    assert data["page_count"] == 10
    assert data["language"] == "es"
    mock_get.assert_called_once()


def test_list_documents_enriched_from_db():
    """Listing documents queries DB metadata and returns enriched list."""
    from app.models.document import DocumentMetadata, DocumentType, DocumentStatus
    from datetime import datetime, timezone

    doc_id = "doc-list-1"
    doc_meta = DocumentMetadata(
        id=doc_id,
        filename=f"{doc_id}_doc.pdf",
        original_filename="doc.pdf",
        document_type=DocumentType.PDF,
        title="Title",
        file_size_bytes=100,
        chunk_count=2,
        status=DocumentStatus.READY,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    mock_db_meta = MagicMock()
    mock_db_meta.author = "Lister Author"
    mock_db_meta.subject = "List Sub"
    mock_db_meta.keywords = "key"
    mock_db_meta.page_count = 3
    mock_db_meta.language = "fr"

    with (
        patch("app.api.v1.documents._get_registry", return_value={doc_id: doc_meta}),
        patch("app.services.document_metadata.get_metadata", new_callable=AsyncMock, return_value=mock_db_meta) as mock_get,
    ):
        response = client.get("/api/v1/documents")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["documents"]) == 1
    doc_res = data["documents"][0]
    assert doc_res["author"] == "Lister Author"
    assert doc_res["page_count"] == 3
    assert doc_res["language"] == "fr"
    mock_get.assert_called_once()


def test_delete_document_calls_delete_metadata():
    """Deleting a document removes it from local registry, disk, ChromaDB, and PostgreSQL."""
    from app.models.document import DocumentMetadata, DocumentType, DocumentStatus
    from datetime import datetime, timezone

    doc_id = "doc-del-1"
    doc_meta = DocumentMetadata(
        id=doc_id,
        filename=f"{doc_id}_doc.pdf",
        original_filename="doc.pdf",
        document_type=DocumentType.PDF,
        title="Title",
        file_size_bytes=100,
        chunk_count=2,
        status=DocumentStatus.READY,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    mock_vs = MagicMock()
    mock_vs.delete_document = AsyncMock(return_value=2)

    with (
        patch("app.api.v1.documents._get_registry", return_value={doc_id: doc_meta}),
        patch("app.api.v1.documents._save_registry") as mock_save,
        patch("app.api.v1.documents.get_vector_store", return_value=mock_vs),
        patch("app.services.document_metadata.delete_metadata", new_callable=AsyncMock) as mock_del_meta,
        patch("pathlib.Path.exists", return_value=True),
        patch("pathlib.Path.unlink") as mock_unlink,
    ):
        response = client.delete(f"/api/v1/documents/{doc_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == doc_id
    mock_del_meta.assert_called_once()
    mock_unlink.assert_called_once()


def test_update_document_success():
    """Patching document title/metadata returns 200 and updates registry/Postgres."""
    from app.models.document import DocumentMetadata, DocumentType, DocumentStatus
    from datetime import datetime, timezone

    doc_id = "doc-patch-1"
    doc_meta = DocumentMetadata(
        id=doc_id,
        filename=f"{doc_id}_doc.pdf",
        original_filename="doc.pdf",
        document_type=DocumentType.PDF,
        title="Original Title",
        file_size_bytes=100,
        chunk_count=2,
        status=DocumentStatus.READY,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    mock_db_meta = MagicMock()
    mock_db_meta.title = "Original Title"

    with (
        patch("app.api.v1.documents._get_registry", return_value={doc_id: doc_meta}),
        patch("app.api.v1.documents._save_registry") as mock_save,
        patch("app.services.document_metadata.get_metadata", new_callable=AsyncMock, return_value=mock_db_meta) as mock_get,
        patch("app.services.document_metadata.store_metadata", new_callable=AsyncMock) as mock_store,
    ):
        response = client.patch(
            f"/api/v1/documents/{doc_id}",
            json={"title": "Renamed Title", "description": "New Description"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Renamed Title"
    assert data["description"] == "New Description"
    assert mock_db_meta.title == "Renamed Title"
    mock_save.assert_called_once()
    mock_store.assert_called_once()


