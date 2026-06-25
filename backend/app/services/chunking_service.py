"""
Chunking Service
Handles splitting extracted document text into overlapping segments (chunks)
while preserving page tracking and document metadata.
"""

from typing import Any
import structlog
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings

logger = structlog.get_logger(__name__)


class DocumentChunk:
    """Represents a single processed chunk with its content, indices, and metadata."""

    def __init__(
        self,
        content: str,
        chunk_index: int,
        document_id: str,
        filename: str,
        page_number: int | None = None,
        custom_metadata: dict[str, Any] | None = None,
    ):
        self.content = content
        self.chunk_index = chunk_index
        self.document_id = document_id
        self.filename = filename
        self.page_number = page_number
        self.custom_metadata = custom_metadata or {}

    def to_metadata(self) -> dict[str, Any]:
        """Generate metadata dictionary for database and vector store persistence."""
        metadata = {
            "document_id": self.document_id,
            "filename": self.filename,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number or 0,
        }
        if self.custom_metadata:
            metadata.update(self.custom_metadata)
        return metadata


class ChunkingService:
    """
    Service responsible for dividing pages of text into smaller segments
    utilizing RecursiveCharacterTextSplitter. Preserves page and metadata links.
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        settings = get_settings()
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap

        # Instantiate splitter with required chunk settings
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def split_pages(
        self,
        pages: list[dict[str, Any]],
        document_id: str,
        filename: str,
        extra_metadata: dict[str, Any] | None = None,
    ) -> list[DocumentChunk]:
        """
        Splits pages of document text into overlapping segments with source page tracking
        and metadata preservation.
        """
        logger.info(
            "Splitting document pages into chunks",
            document_id=document_id,
            pages_count=len(pages),
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

        chunks: list[DocumentChunk] = []
        chunk_index = 0

        for page_data in pages:
            text = page_data.get("text", "")
            page_num = page_data.get("page")

            if not text.strip():
                continue

            splits = self.text_splitter.split_text(text)
            for split in splits:
                if split.strip():
                    chunks.append(
                        DocumentChunk(
                            content=split.strip(),
                            chunk_index=chunk_index,
                            document_id=document_id,
                            filename=filename,
                            page_number=page_num,
                            custom_metadata=extra_metadata,
                        )
                    )
                    chunk_index += 1

        logger.info(
            "Completed chunking document",
            document_id=document_id,
            total_chunks=len(chunks),
        )
        return chunks
