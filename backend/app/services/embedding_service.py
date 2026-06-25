"""Embedding Service.

Generates vector embeddings using sentence-transformers.
Implements optimized caching, device-aware fallback loading, and a
thread-safe singleton pattern.
"""

from functools import lru_cache
import threading
from typing import Any, Dict, List, Optional

from sentence_transformers import SentenceTransformer
import structlog
import torch

from app.config import get_settings

logger = structlog.get_logger(__name__)


# ── Utilities ────────────────────────────────────────────────────────


def detect_device() -> str:
    """Detect the most efficient PyTorch hardware device available.

    Prioritizes CUDA -> MPS -> CPU.

    Returns:
        The device string to be passed to PyTorch/SentenceTransformers.
    """
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


# ── Thread-Safe Embedding Cache ──────────────────────────────────────


class EmbeddingCache:
    """Thread-safe bounded in-memory cache for text embeddings."""

    def __init__(self, max_size: int = 10000) -> None:
        """Initialize the embedding cache.

        Args:
            max_size: Maximum number of embeddings to keep in cache.
        """
        self._cache: Dict[str, List[float]] = {}
        self._max_size = max_size
        self._lock = threading.Lock()

    def get(self, text: str) -> Optional[List[float]]:
        """Retrieve cached embedding for a given text.

        Args:
            text: The text string to look up.

        Returns:
            The embedding list if cached, else None.
        """
        with self._lock:
            return self._cache.get(text)

    def set(self, text: str, embedding: List[float]) -> None:
        """Cache an embedding for a text string.

        Uses FIFO/oldest-key eviction if capacity is reached.

        Args:
            text: The text string.
            embedding: The embedding list to cache.
        """
        with self._lock:
            if len(self._cache) >= self._max_size:
                try:
                    oldest_key = next(iter(self._cache))
                    self._cache.pop(oldest_key)
                except StopIteration:
                    pass
            self._cache[text] = embedding

    def clear(self) -> None:
        """Clear all cached embeddings."""
        with self._lock:
            self._cache.clear()


# ── Embedding Service ────────────────────────────────────────────────


class EmbeddingService:
    """HuggingFace sentence-transformer embedding service.

    Generates semantic vector embeddings for text, optimized with caching,
    automatic device detection (GPU/CPU fallback), and thread-safety.
    """

    def __init__(self) -> None:
        """Initialize the embedding service."""
        settings = get_settings()
        self.model_name = settings.embedding_model
        self.cache_dir = settings.huggingface_cache_dir
        self._model: Optional[SentenceTransformer] = None
        self._model_lock = threading.Lock()
        self.cache = EmbeddingCache()
        logger.info(
            "Embedding service initialized",
            model_name=self.model_name,
            cache_dir=self.cache_dir,
        )

    def _get_model(self) -> SentenceTransformer:
        """Lazy-load the model in a thread-safe manner.

        Detects GPU (CUDA/MPS) and falls back to CPU if unavailable.

        Returns:
            The loaded SentenceTransformer model.

        Raises:
            RuntimeError: If model loading fails.
        """
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    device = detect_device()
                    logger.info(
                        "Loading embedding model",
                        model=self.model_name,
                        device=device,
                    )
                    try:
                        self._model = SentenceTransformer(
                            self.model_name,
                            cache_folder=self.cache_dir,
                            device=device,
                        )
                        logger.info(
                            "Embedding model loaded successfully",
                            model=self.model_name,
                            device=device,
                            dimensions=self._model.get_sentence_embedding_dimension(),
                        )
                    except Exception as e:
                        logger.error(
                            "Failed to load embedding model",
                            model=self.model_name,
                            device=device,
                            error=str(e),
                        )
                        # CPU Fallback retry
                        if device != "cpu":
                            logger.warning(
                                "Retrying model load with CPU fallback",
                                model=self.model_name,
                            )
                            try:
                                self._model = SentenceTransformer(
                                    self.model_name,
                                    cache_folder=self.cache_dir,
                                    device="cpu",
                                )
                                logger.info(
                                    "Embedding model loaded successfully with CPU fallback",
                                    model=self.model_name,
                                )
                                return self._model
                            except Exception as inner_e:
                                logger.error(
                                    "CPU fallback failed as well",
                                    model=self.model_name,
                                    error=str(inner_e),
                                )
                        raise RuntimeError(
                            f"Failed to initialize embedding model: {str(e)}"
                        ) from e
        return self._model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts.

        Uses the local thread-safe cache to avoid recomputing embeddings for
        texts that have been processed before.

        Args:
            texts: A list of text strings to embed.

        Returns:
            A list of embedding vectors (list of floats).

        Raises:
            RuntimeError: If embedding generation fails.
        """
        if not texts:
            return []

        results: List[Optional[List[float]]] = [None] * len(texts)
        uncached_indices: List[int] = []
        uncached_texts: List[str] = []

        # Check cache
        for idx, text in enumerate(texts):
            cached = self.cache.get(text)
            if cached is not None:
                results[idx] = cached
            else:
                uncached_indices.append(idx)
                uncached_texts.append(text)

        # Generate embeddings for uncached texts
        if uncached_texts:
            logger.debug(
                "Generating embeddings for uncached texts",
                count=len(uncached_texts),
            )
            try:
                model = self._get_model()

                # Deduplicate unique uncached texts to minimize inference payload
                unique_uncached_texts = list(set(uncached_texts))

                raw_embeddings = model.encode(
                    unique_uncached_texts,
                    batch_size=32,
                    show_progress_bar=False,
                    normalize_embeddings=True,
                )

                text_to_embedding = {}
                for text, emb in zip(unique_uncached_texts, raw_embeddings):
                    if hasattr(emb, "tolist"):
                        text_to_embedding[text] = emb.tolist()
                    elif hasattr(emb, "numpy"):
                        text_to_embedding[text] = emb.numpy().tolist()
                    else:
                        text_to_embedding[text] = list(emb)

                # Update cache and results list
                for text, emb in text_to_embedding.items():
                    self.cache.set(text, emb)

                for idx in uncached_indices:
                    results[idx] = text_to_embedding[texts[idx]]

            except Exception as e:
                logger.error("Failed to generate text embeddings", error=str(e))
                raise RuntimeError(f"Embedding generation failed: {str(e)}") from e

        # Fallback verification
        final_embeddings: List[List[float]] = []
        for emb in results:
            if emb is None:
                raise RuntimeError(
                    "Failed to resolve embedding for all input texts."
                )
            final_embeddings.append(emb)

        return final_embeddings

    def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a single query string.

        Args:
            query: The query string to embed.

        Returns:
            The embedding vector (list of floats).

        Raises:
            RuntimeError: If query embedding fails.
        """
        cached = self.cache.get(query)
        if cached is not None:
            return cached

        embeddings = self.embed_texts([query])
        if not embeddings:
            raise RuntimeError("Failed to generate embedding for query.")
        return embeddings[0]

    @property
    def embedding_dimension(self) -> int:
        """Return the dimension of embeddings this model produces.

        Returns:
            The embedding dimension.
        """
        return self._get_model().get_sentence_embedding_dimension()


@lru_cache()
def get_embedding_service() -> EmbeddingService:
    """Cached singleton embedding service.

    Returns:
        The singleton instance of EmbeddingService.
    """
    return EmbeddingService()
