"""Vector Store Service.

Manages ChromaDB collections for document storage, semantic retrieval, and
metadata filtering with a thread-safe singleton client pattern.
"""

from functools import lru_cache
import threading
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
import structlog

from app.config import get_settings
from app.models.query import SourceChunk
from app.services.chunking_service import DocumentChunk
from app.services.embedding_service import get_embedding_service

logger = structlog.get_logger(__name__)


# ── Exceptions ────────────────────────────────────────────────────────


class VectorStoreError(Exception):
    """Base exception for all vector store operations."""

    pass


class CollectionNotFoundError(VectorStoreError):
    """Raised when a requested ChromaDB collection is not found."""

    pass


class EmbeddingError(VectorStoreError):
    """Raised when embedding generation fails."""

    pass


class ChromaConnectionError(VectorStoreError):
    """Raised when connecting to ChromaDB fails."""

    pass


# ── Thread-Safe Singleton Client ─────────────────────────────────────


class ChromaClientSingleton:
    """Thread-safe singleton class for the persistent ChromaDB client."""

    _instance: Optional[chromadb.PersistentClient] = None
    _lock = threading.Lock()

    @classmethod
    def get_client(cls, path: str) -> chromadb.PersistentClient:
        """Get the singleton instance of the persistent ChromaDB client.

        Args:
            path: The filesystem path where the Chroma database is persisted.

        Returns:
            The persistent ChromaDB client instance.

        Raises:
            ChromaConnectionError: If connection to ChromaDB fails.
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    logger.info("Initializing persistent ChromaDB client", path=path)
                    try:
                        cls._instance = chromadb.PersistentClient(
                            path=path,
                            settings=ChromaSettings(
                                anonymized_telemetry=False,
                                allow_reset=True,
                            ),
                        )
                    except Exception as e:
                        logger.error(
                            "Failed to initialize ChromaDB client",
                            path=path,
                            error=str(e),
                        )
                        raise ChromaConnectionError(
                            f"Failed to connect to ChromaDB at {path}: {str(e)}"
                        ) from e
        return cls._instance


# ── Vector Store Service ─────────────────────────────────────────────


class VectorStoreService:
    """ChromaDB-backed vector store for document chunks.

    Handles CRUD operations on vector embeddings, metadata filtering, collection
    management, and lifecycle operations.
    """

    def __init__(self) -> None:
        """Initialize the vector store service with the singleton client.

        Raises:
            VectorStoreError: If initialization fails.
        """
        try:
            settings = get_settings()
            self.embedding_service = get_embedding_service()
            self.client = ChromaClientSingleton.get_client(str(settings.chroma_path))
            self.collection_name = settings.chroma_collection_name
            self._collection: Optional[chromadb.Collection] = None
            logger.info(
                "Vector store service initialized",
                default_collection=self.collection_name,
            )
        except Exception as e:
            logger.error("Error initializing vector store service", error=str(e))
            raise VectorStoreError(
                f"Error initializing vector store service: {str(e)}"
            ) from e

    @property
    def collection(self) -> chromadb.Collection:
        """Get or lazy-create the default collection with cosine similarity.

        Returns:
            The default ChromaDB collection object.

        Raises:
            VectorStoreError: If getting or creating the default collection fails.
        """
        if self._collection is None:
            try:
                self._collection = self.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception as e:
                logger.error(
                    "Failed to retrieve or create default collection",
                    collection=self.collection_name,
                    error=str(e),
                )
                raise VectorStoreError(
                    f"Failed to retrieve default collection: {str(e)}"
                ) from e
        return self._collection

    # ── Collection Management ────────────────────────────────────────

    def create_collection(
        self,
        name: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> chromadb.Collection:
        """Create a new collection with the given name and metadata.

        Args:
            name: The name of the collection to create.
            metadata: Optional dictionary of collection metadata. Defaults to None.

        Returns:
            The newly created ChromaDB collection.

        Raises:
            VectorStoreError: If collection creation fails.
        """
        logger.info("Creating ChromaDB collection", name=name, metadata=metadata)
        try:
            existing_names = self.list_collections()
            if name in existing_names:
                raise VectorStoreError(f"Collection '{name}' already exists.")

            return self.client.create_collection(name=name, metadata=metadata)
        except VectorStoreError:
            raise
        except Exception as e:
            logger.error("Failed to create collection", name=name, error=str(e))
            raise VectorStoreError(
                f"Failed to create collection '{name}': {str(e)}"
            ) from e

    def get_collection(self, name: str) -> chromadb.Collection:
        """Retrieve an existing collection by name.

        Args:
            name: The name of the collection to retrieve.

        Returns:
            The retrieved ChromaDB collection.

        Raises:
            CollectionNotFoundError: If the collection does not exist.
            VectorStoreError: If retrieval fails.
        """
        logger.debug("Retrieving ChromaDB collection", name=name)
        try:
            return self.client.get_collection(name=name)
        except Exception as e:
            try:
                existing_names = self.list_collections()
                if name not in existing_names:
                    logger.warning("Collection not found", name=name)
                    raise CollectionNotFoundError(f"Collection '{name}' not found.")
            except CollectionNotFoundError:
                raise
            except Exception as inner_e:
                logger.error(
                    "Error listing collections during safety check",
                    error=str(inner_e),
                )

            logger.error("Failed to retrieve collection", name=name, error=str(e))
            raise VectorStoreError(
                f"Failed to retrieve collection '{name}': {str(e)}"
            ) from e

    def get_or_create_collection(
        self,
        name: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> chromadb.Collection:
        """Retrieve a collection if it exists, or create a new one.

        Args:
            name: The name of the collection.
            metadata: Optional metadata for the collection if created. Defaults to
              None.

        Returns:
            The retrieved or newly created collection.

        Raises:
            VectorStoreError: If retrieval or creation fails.
        """
        logger.info(
            "Getting or creating ChromaDB collection",
            name=name,
            metadata=metadata,
        )
        try:
            return self.client.get_or_create_collection(name=name, metadata=metadata)
        except Exception as e:
            logger.error(
                "Failed to get or create collection", name=name, error=str(e)
            )
            raise VectorStoreError(
                f"Failed to get or create collection '{name}': {str(e)}"
            ) from e

    def list_collections(self) -> List[str]:
        """List the names of all existing collections.

        Returns:
            A list of collection names.

        Raises:
            VectorStoreError: If listing collections fails.
        """
        logger.debug("Listing all ChromaDB collections")
        try:
            collections = self.client.list_collections()
            return [col.name for col in collections]
        except Exception as e:
            logger.error("Failed to list collections", error=str(e))
            raise VectorStoreError(f"Failed to list collections: {str(e)}") from e

    def delete_collection(self, name: str) -> None:
        """Delete a collection by name.

        Args:
            name: The name of the collection to delete.

        Raises:
            CollectionNotFoundError: If the collection does not exist.
            VectorStoreError: If deletion fails.
        """
        logger.info("Deleting ChromaDB collection", name=name)
        try:
            existing_names = self.list_collections()
            if name not in existing_names:
                raise CollectionNotFoundError(f"Collection '{name}' not found.")

            self.client.delete_collection(name=name)

            # Clear cache if the deleted collection is the active default instance
            if self.collection_name == name:
                self._collection = None

            logger.info("Collection deleted successfully", name=name)
        except CollectionNotFoundError:
            raise
        except Exception as e:
            logger.error("Failed to delete collection", name=name, error=str(e))
            raise VectorStoreError(
                f"Failed to delete collection '{name}': {str(e)}"
            ) from e

    # ── Chunk Management ─────────────────────────────────────────────

    async def add_chunks(
        self,
        chunks: List[DocumentChunk],
        collection_name: Optional[str] = None,
        batch_size: int = 100,
    ) -> int:
        """Add document chunks to the vector store.

        Uses batch embedding generation and insertion.

        Args:
            chunks: A list of DocumentChunk objects to add.
            collection_name: The name of the collection to insert into. If None,
              uses default.
            batch_size: The number of chunks to process and insert in each batch.
              Defaults to 100.

        Returns:
            The number of chunks successfully added.

        Raises:
            VectorStoreError: If chunk insertion fails.
        """
        if not chunks:
            return 0

        target_name = collection_name or self.collection_name
        logger.info(
            "Adding chunks to vector store",
            count=len(chunks),
            collection=target_name,
            batch_size=batch_size,
        )

        try:
            coll = self.get_or_create_collection(target_name)
        except Exception as e:
            raise VectorStoreError(
                f"Could not retrieve or create collection '{target_name}': {str(e)}"
            ) from e

        total_added = 0

        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i : i + batch_size]
            try:
                texts = [chunk.content for chunk in batch_chunks]

                try:
                    embeddings = self.embedding_service.embed_texts(texts)
                except Exception as emb_err:
                    logger.error("Embedding generation failed", error=str(emb_err))
                    raise EmbeddingError(
                        f"Embedding generation failed: {str(emb_err)}"
                    ) from emb_err

                ids = [
                    f"{chunk.document_id}__chunk_{chunk.chunk_index}"
                    for chunk in batch_chunks
                ]
                metadatas = [chunk.to_metadata() for chunk in batch_chunks]

                logger.debug(
                    "Upserting batch to collection",
                    collection=target_name,
                    batch_index=i // batch_size,
                    batch_len=len(batch_chunks),
                )

                coll.upsert(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas,
                )
                total_added += len(batch_chunks)
            except (EmbeddingError, VectorStoreError):
                raise
            except Exception as e:
                logger.error(
                    "Failed to upsert batch to ChromaDB",
                    batch_start=i,
                    error=str(e),
                )
                raise VectorStoreError(
                    f"Failed to insert batch starting at index {i}: {str(e)}"
                ) from e

        logger.info(
            "All chunks added successfully",
            total_added=total_added,
            collection=target_name,
        )
        return total_added

    # ── Search & Retrieval ───────────────────────────────────────────

    async def query(
        self,
        query_text: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        collection_name: Optional[str] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[SourceChunk]:
        """Perform semantic similarity search over stored documents.

        Supports custom metadata filtering (`where`) combined with `document_ids`
        filtering.

        Args:
            query_text: The query string to search for.
            top_k: The number of top results to return. Defaults to 5.
            document_ids: Optional list of document IDs to filter by. Defaults to
              None.
            collection_name: Optional name of collection to query. If None, uses
              default.
            where: Optional dict for advanced metadata filtering query. Defaults
              to None.

        Returns:
            A list of SourceChunk objects matching the query.

        Raises:
            VectorStoreError: If query execution fails.
        """
        target_name = collection_name or self.collection_name
        logger.info(
            "Executing semantic search query",
            query_text=query_text[:50],
            collection=target_name,
            top_k=top_k,
        )

        try:
            coll = self.get_collection(target_name)
        except CollectionNotFoundError:
            logger.warning("Query target collection not found", collection=target_name)
            return []
        except Exception as e:
            raise VectorStoreError(
                f"Failed to access collection '{target_name}' for query: {str(e)}"
            ) from e

        try:
            query_embedding = self.embedding_service.embed_query(query_text)
        except Exception as emb_err:
            logger.error("Query embedding generation failed", error=str(emb_err))
            raise EmbeddingError(
                f"Query embedding generation failed: {str(emb_err)}"
            ) from emb_err

        # Build combined where filter from document_ids and custom where dict
        where_filter = None
        filters = []

        if document_ids:
            if len(document_ids) == 1:
                filters.append({"document_id": document_ids[0]})
            else:
                filters.append({"document_id": {"$in": document_ids}})

        if where:
            filters.append(where)

        if len(filters) == 1:
            where_filter = filters[0]
        elif len(filters) > 1:
            where_filter = {"$and": filters}

        try:
            total_elements = coll.count()
            if total_elements == 0:
                logger.debug("Collection is empty, returning no results")
                return []

            results = coll.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, total_elements),
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(
                "Failed to query collection from ChromaDB",
                collection=target_name,
                error=str(e),
            )
            raise VectorStoreError(f"Query execution failed: {str(e)}") from e

        source_chunks = []
        if not results or not results.get("ids") or not results["ids"][0]:
            return source_chunks

        # Convert results to SourceChunk format
        for i, (doc_id, document, metadata, distance) in enumerate(
            zip(
                results["ids"][0],
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        ):
            # cosine distance to similarity score
            relevance_score = max(0.0, 1.0 - distance)

            source_chunks.append(
                SourceChunk(
                    document_id=metadata.get("document_id", ""),
                    document_filename=metadata.get("filename", ""),
                    chunk_index=metadata.get("chunk_index", i),
                    content=document,
                    relevance_score=round(relevance_score, 4),
                    page_number=metadata.get("page_number") or None,
                )
            )

        return source_chunks

    # ── Deletion & Stats ─────────────────────────────────────────────

    async def delete_document(
        self,
        document_id: str,
        collection_name: Optional[str] = None,
    ) -> int:
        """Delete all document chunks belonging to a specific document.

        Args:
            document_id: The ID of the document to delete.
            collection_name: Optional name of the collection. If None, uses default.

        Returns:
            The number of chunks deleted.

        Raises:
            VectorStoreError: If deletion fails.
        """
        target_name = collection_name or self.collection_name
        logger.info(
            "Deleting document chunks from vector store",
            document_id=document_id,
            collection=target_name,
        )

        try:
            coll = self.get_collection(target_name)
        except CollectionNotFoundError:
            logger.warning(
                "Target collection not found for deletion",
                collection=target_name,
            )
            return 0
        except Exception as e:
            raise VectorStoreError(
                f"Failed to retrieve collection '{target_name}': {str(e)}"
            ) from e

        try:
            results = coll.get(
                where={"document_id": document_id},
                include=[],
            )
            ids_to_delete = results.get("ids", [])

            if ids_to_delete:
                coll.delete(ids=ids_to_delete)
                logger.info(
                    "Deleted document chunks successfully",
                    document_id=document_id,
                    count=len(ids_to_delete),
                    collection=target_name,
                )
            return len(ids_to_delete)
        except Exception as e:
            logger.error(
                "Failed to delete document from ChromaDB",
                document_id=document_id,
                error=str(e),
            )
            raise VectorStoreError(
                f"Failed to delete document '{document_id}': {str(e)}"
            ) from e

    async def get_document_chunk_count(
        self,
        document_id: str,
        collection_name: Optional[str] = None,
    ) -> int:
        """Return the number of stored chunks for a specific document.

        Args:
            document_id: The ID of the document.
            collection_name: Optional name of the collection. If None, uses default.

        Returns:
            The count of chunks found.

        Raises:
            VectorStoreError: If count retrieval fails.
        """
        target_name = collection_name or self.collection_name
        try:
            coll = self.get_collection(target_name)
        except CollectionNotFoundError:
            return 0
        except Exception as e:
            raise VectorStoreError(
                f"Failed to retrieve collection '{target_name}': {str(e)}"
            ) from e

        try:
            results = coll.get(
                where={"document_id": document_id},
                include=[],
            )
            return len(results.get("ids", []))
        except Exception as e:
            logger.error(
                "Failed to count document chunks",
                document_id=document_id,
                error=str(e),
            )
            raise VectorStoreError(
                f"Failed to retrieve chunk count for '{document_id}': {str(e)}"
            ) from e

    async def get_all_document_ids(
        self,
        collection_name: Optional[str] = None,
    ) -> List[str]:
        """Return all unique document IDs stored in a collection.

        Args:
            collection_name: Optional name of the collection. If None, uses default.

        Returns:
            A list of unique document IDs.

        Raises:
            VectorStoreError: If document ID retrieval fails.
        """
        target_name = collection_name or self.collection_name
        try:
            coll = self.get_collection(target_name)
        except CollectionNotFoundError:
            return []
        except Exception as e:
            raise VectorStoreError(
                f"Failed to retrieve collection '{target_name}': {str(e)}"
            ) from e

        try:
            results = coll.get(include=["metadatas"])
            doc_ids = set()
            for meta in results.get("metadatas", []):
                if meta and "document_id" in meta:
                    doc_ids.add(meta["document_id"])
            return list(doc_ids)
        except Exception as e:
            logger.error(
                "Failed to retrieve unique document IDs",
                collection=target_name,
                error=str(e),
            )
            raise VectorStoreError(f"Failed to retrieve document IDs: {str(e)}") from e

    @property
    def total_chunks(self) -> int:
        """Return the total number of chunks stored in the default collection.

        Returns:
            The total chunk count.
        """
        try:
            return self.collection.count()
        except Exception as e:
            logger.error("Failed to get total chunk count", error=str(e))
            return 0

    def get_total_chunks(self, collection_name: Optional[str] = None) -> int:
        """Get the total count of chunks in a collection.

        Args:
            collection_name: Optional collection name. If None, uses default.

        Returns:
            The count of chunks in the collection.

        Raises:
            VectorStoreError: If retrieval fails.
        """
        target_name = collection_name or self.collection_name
        try:
            coll = self.get_collection(target_name)
            return coll.count()
        except CollectionNotFoundError:
            return 0
        except Exception as e:
            logger.error(
                "Failed to get total count for collection",
                collection=target_name,
                error=str(e),
            )
            raise VectorStoreError(f"Failed to get collection count: {str(e)}") from e


@lru_cache()
def get_vector_store() -> VectorStoreService:
    """Cached singleton vector store.

    Returns:
        The singleton instance of VectorStoreService.
    """
    return VectorStoreService()
