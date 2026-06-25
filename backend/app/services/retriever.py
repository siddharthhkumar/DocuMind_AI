"""Retriever Service.

Decoupled retrieval logic to perform semantic search queries
over document vectors in ChromaDB, returning structured results.
"""

import threading
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
import structlog

from app.services.vector_store import VectorStoreService, get_vector_store

logger = structlog.get_logger(__name__)


# ── Data Models ───────────────────────────────────────────────────────


class RetrievedChunk(BaseModel):
    """Clean model representing a retrieved document chunk for RAG.

    Attributes:
        document_name: The filename of the original document.
        page_number: The page number where the chunk is located (None if not
          tracked).
        chunk_text: The textual content of the chunk.
        similarity_score: The similarity/relevance score, between 0.0 and 1.0.
    """

    document_name: str = Field(
        ..., description="The filename of the original document"
    )
    page_number: Optional[int] = Field(
        None, description="The page number where the chunk is located"
    )
    chunk_text: str = Field(..., description="The textual content of the chunk")
    similarity_score: float = Field(
        ...,
        description="The similarity/relevance score, between 0.0 and 1.0",
        ge=0.0,
        le=1.0,
    )


# ── Retriever Service ────────────────────────────────────────────────


class RetrieverService:
    """Service to retrieve relevant document chunks using the vector store.

    Implements a clean architecture retrieval pattern.
    """

    def __init__(self, vector_store: Optional[VectorStoreService] = None) -> None:
        """Initialize the retriever service.

        Args:
            vector_store: Optional VectorStoreService dependency. If None, uses
              the singleton default vector store.
        """
        self.vector_store = vector_store or get_vector_store()
        logger.info("Retriever service initialized")

    async def retrieve(
        self,
        question: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        collection_name: Optional[str] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievedChunk]:
        """Retrieve the top-K most semantically similar chunks for a question.

        Args:
            question: The user query or question.
            top_k: The number of top chunks to retrieve. Defaults to 5.
            document_ids: Optional list of document IDs to restrict the search.
            collection_name: Optional name of the ChromaDB collection to
              retrieve from.
            where: Optional additional metadata filters.

        Returns:
            A list of RetrievedChunk objects containing document name, page
            number, chunk text, and similarity score.

        Raises:
            Exception: If the underlying vector store retrieval fails.
        """
        logger.info(
            "Starting retrieval for question",
            question=question[:50],
            top_k=top_k,
            document_ids=document_ids,
        )

        try:
            source_chunks = await self.vector_store.query(
                query_text=question,
                top_k=top_k,
                document_ids=document_ids,
                collection_name=collection_name,
                where=where,
            )

            retrieved_chunks = [
                RetrievedChunk(
                    document_name=chunk.document_filename,
                    page_number=chunk.page_number,
                    chunk_text=chunk.content,
                    similarity_score=chunk.relevance_score,
                )
                for chunk in source_chunks
            ]

            logger.info(
                "Successfully retrieved chunks",
                count=len(retrieved_chunks),
            )
            return retrieved_chunks

        except Exception as e:
            logger.error("Retriever service query execution failed", error=str(e))
            raise


# Cached singleton retriever service
_retriever_service_instance: Optional[RetrieverService] = None
_retriever_lock = threading.Lock()


def get_retriever_service(
    vector_store: Optional[VectorStoreService] = None,
) -> RetrieverService:
    """Get the cached singleton retriever service instance.

    Args:
        vector_store: Optional VectorStoreService dependency.

    Returns:
        The singleton instance of RetrieverService.
    """
    global _retriever_service_instance
    if _retriever_service_instance is None:
        with _retriever_lock:
            if _retriever_service_instance is None:
                _retriever_service_instance = RetrieverService(
                    vector_store=vector_store
                )
    return _retriever_service_instance
