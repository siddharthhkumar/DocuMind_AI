"""Tests for Vector Store Service."""

import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.config import get_settings
from app.services.chunking_service import DocumentChunk
from app.services.vector_store import (
    ChromaClientSingleton,
    CollectionNotFoundError,
    VectorStoreError,
    get_vector_store,
)


@pytest.fixture(scope="function")
def clean_chroma_dir(monkeypatch, tmp_path):
    """Fixture to set a clean temporary directory for ChromaDB and clear settings cache."""
    # Use a unique temp path for each test function
    db_path = tmp_path / "test_chroma_db"
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(db_path))

    # Clear the lru_caches to reload settings and vector store with the new path
    get_settings.cache_clear()
    get_vector_store.cache_clear()
    ChromaClientSingleton._instance = None

    yield db_path

    # Cleanup after test with ignore_errors=True to handle Windows file locks
    if db_path.exists():
        shutil.rmtree(db_path, ignore_errors=True)

    get_settings.cache_clear()
    get_vector_store.cache_clear()
    ChromaClientSingleton._instance = None


def test_singleton_client(clean_chroma_dir):
    """Test that ChromaClientSingleton always returns the same instance."""
    from app.config import get_settings

    settings = get_settings()

    client1 = ChromaClientSingleton.get_client(str(settings.chroma_path))
    client2 = ChromaClientSingleton.get_client(str(settings.chroma_path))

    assert client1 is client2


def test_collection_lifecycle(clean_chroma_dir):
    """Test creating, getting, listing, and deleting collections."""
    vs = get_vector_store()

    # 1. Create collection
    col = vs.create_collection("test_lifecycle_col")
    assert col.name == "test_lifecycle_col"

    # 2. Duplicate creation should fail
    with pytest.raises(VectorStoreError):
        vs.create_collection("test_lifecycle_col")

    # 3. Get collection
    col_retrieved = vs.get_collection("test_lifecycle_col")
    assert col_retrieved.name == "test_lifecycle_col"

    # 4. Get non-existent should raise CollectionNotFoundError
    with pytest.raises(CollectionNotFoundError):
        vs.get_collection("non_existent_collection")

    # 5. List collections
    collections = vs.list_collections()
    assert "test_lifecycle_col" in collections

    # 6. Delete collection
    vs.delete_collection("test_lifecycle_col")
    assert "test_lifecycle_col" not in vs.list_collections()

    # 7. Delete non-existent should raise CollectionNotFoundError
    with pytest.raises(CollectionNotFoundError):
        vs.delete_collection("test_lifecycle_col")


@pytest.mark.asyncio
async def test_add_chunks_and_query(clean_chroma_dir):
    """Test batch inserting document chunks and querying them."""
    vs = get_vector_store()

    # Mock embedding service to avoid HuggingFace model download/load in unit tests
    mock_emb = MagicMock()
    # Dynamically return embeddings matching input count
    mock_emb.embed_texts.side_effect = lambda texts: [[0.1] * 384 for _ in texts]
    mock_emb.embed_query.return_value = [0.1] * 384

    with patch(
        "app.services.vector_store.get_embedding_service", return_value=mock_emb
    ):
        # We assign the mocked embedding service
        vs.embedding_service = mock_emb

        chunks = [
            DocumentChunk(
                content="This is the first test chunk content.",
                chunk_index=0,
                document_id="doc_xyz",
                filename="test.txt",
                page_number=1,
            ),
            DocumentChunk(
                content="This is the second test chunk content.",
                chunk_index=1,
                document_id="doc_xyz",
                filename="test.txt",
                page_number=2,
            ),
        ]

        # Add chunks with batch size 1 to test batching loop
        added = await vs.add_chunks(
            chunks, collection_name="test_query_col", batch_size=1
        )
        assert added == 2

        # Verify chunk count
        count = await vs.get_document_chunk_count(
            "doc_xyz", collection_name="test_query_col"
        )
        assert count == 2

        # Verify total chunks
        assert vs.get_total_chunks("test_query_col") == 2

        # Verify doc IDs
        doc_ids = await vs.get_all_document_ids("test_query_col")
        assert doc_ids == ["doc_xyz"]

        # Query chunks
        results = await vs.query(
            query_text="first test chunk",
            top_k=2,
            collection_name="test_query_col",
        )
        assert len(results) == 2
        assert results[0].document_id == "doc_xyz"
        assert results[0].document_filename == "test.txt"

        # Query chunks with custom metadata filter (e.g. page_number == 1)
        filtered_results = await vs.query(
            query_text="first test chunk",
            top_k=2,
            collection_name="test_query_col",
            where={"page_number": 1},
        )
        assert len(filtered_results) == 1
        assert filtered_results[0].page_number == 1

        # Delete document
        deleted = await vs.delete_document(
            "doc_xyz", collection_name="test_query_col"
        )
        assert deleted == 2
        assert (
            await vs.get_document_chunk_count(
                "doc_xyz", collection_name="test_query_col"
            )
            == 0
        )
