"""Tests for Embedding Service."""

from unittest.mock import MagicMock, patch
import pytest

from app.services.embedding_service import (
    EmbeddingService,
    get_embedding_service,
    detect_device,
)


@pytest.fixture(autouse=True)
def clear_caches():
    """Clear lru caches before/after each test."""
    get_embedding_service.cache_clear()
    yield
    get_embedding_service.cache_clear()


def test_singleton_pattern():
    """Test that get_embedding_service always returns the same instance."""
    svc1 = get_embedding_service()
    svc2 = get_embedding_service()
    assert svc1 is svc2


def test_device_detection():
    """Test device detection logic based on PyTorch hardware availability."""
    with patch("torch.cuda.is_available", return_value=True):
        assert detect_device() == "cuda"

    with patch("torch.cuda.is_available", return_value=False), \
         patch("torch.backends.mps.is_available", return_value=True):
        assert detect_device() == "mps"

    with patch("torch.cuda.is_available", return_value=False), \
         patch("torch.backends.mps.is_available", return_value=False):
        assert detect_device() == "cpu"


def test_embedding_caching():
    """Test that text embeddings are successfully cached and reused."""
    svc = EmbeddingService()

    # Create a mock model to avoid actual inference
    mock_model = MagicMock()
    mock_model.encode.return_value = [[0.55] * 384]
    svc._model = mock_model

    # First call: uncached text
    res1 = svc.embed_texts(["cached_text_123"])
    assert res1 == [[0.55] * 384]
    assert mock_model.encode.call_count == 1

    # Second call: same text should hit the cache and not invoke mock_model.encode
    res2 = svc.embed_texts(["cached_text_123"])
    assert res2 == [[0.55] * 384]
    assert mock_model.encode.call_count == 1  # Still 1


def test_embedding_deduplication():
    """Test that identical texts in a single batch are deduplicated before embedding."""
    svc = EmbeddingService()

    mock_model = MagicMock()
    mock_model.encode.return_value = [[0.77] * 384]
    svc._model = mock_model

    # Batch with duplicate texts
    res = svc.embed_texts(["dup_text", "dup_text"])
    assert len(res) == 2
    assert res[0] == [0.77] * 384
    assert res[1] == [0.77] * 384

    # model.encode should be called with only one unique item
    mock_model.encode.assert_called_once()
    called_args = mock_model.encode.call_args[0][0]
    assert len(called_args) == 1
    assert called_args[0] == "dup_text"


def test_cpu_fallback():
    """Test that if loading on GPU fails, CPU fallback is attempted."""
    svc = EmbeddingService()

    # Mock detect_device to return cuda
    with patch("app.services.embedding_service.detect_device", return_value="cuda"), \
         patch("app.services.embedding_service.SentenceTransformer") as mock_transformer:
        
        # Make the first call (for CUDA) raise an exception, and the second call (for CPU fallback) succeed
        mock_transformer.side_effect = [Exception("GPU allocation failed"), MagicMock()]

        # Trigger lazy model load
        model = svc._get_model()
        
        # Verify SentenceTransformer was called twice: first with cuda, then with cpu
        assert mock_transformer.call_count == 2
        mock_transformer.assert_any_call(svc.model_name, cache_folder=svc.cache_dir, device="cuda")
        mock_transformer.assert_any_call(svc.model_name, cache_folder=svc.cache_dir, device="cpu")
        assert model is not None
