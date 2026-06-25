"""
Document Processor Service
Handles text extraction from PDF, DOCX, TXT files and splitting into chunks.
"""

import io
from pathlib import Path
from typing import Generator

import structlog
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings

logger = structlog.get_logger(__name__)


class DocumentChunk:
    """A single text chunk extracted from a document."""

    def __init__(
        self,
        content: str,
        chunk_index: int,
        document_id: str,
        filename: str,
        page_number: int | None = None,
    ):
        self.content = content
        self.chunk_index = chunk_index
        self.document_id = document_id
        self.filename = filename
        self.page_number = page_number

    def to_metadata(self) -> dict:
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number or 0,
        }


class DocumentProcessorService:
    """
    Extracts text from supported document formats and splits into chunks
    suitable for embedding and retrieval.
    """

    def __init__(self):
        settings = get_settings()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self.supported_types = settings.allowed_extensions_list

    async def process_file(
        self,
        file_path: Path,
        document_id: str,
        filename: str,
    ) -> list[DocumentChunk]:
        """
        Main entry point: extract text from file, split into chunks.
        Returns a list of DocumentChunk objects ready for embedding.
        """
        extension = file_path.suffix.lower().lstrip(".")
        logger.info(
            "Processing document",
            document_id=document_id,
            filename=filename,
            extension=extension,
        )

        if extension == "pdf":
            pages = await self._extract_pdf(file_path)
        elif extension == "docx":
            pages = await self._extract_docx(file_path)
        elif extension == "txt":
            pages = await self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {extension}")

        chunks = self._split_pages_into_chunks(pages, document_id, filename)
        logger.info(
            "Document processed",
            document_id=document_id,
            chunk_count=len(chunks),
        )
        return chunks

    async def _extract_pdf(self, file_path: Path) -> list[dict]:
        """Extract text from PDF using PyPDFLoader."""
        try:
            import asyncio
            from langchain_community.document_loaders import PyPDFLoader

            # Since PyPDFLoader's load is synchronous, we run it in an executor to avoid blocking the event loop
            loader = PyPDFLoader(str(file_path))
            loop = asyncio.get_running_loop()
            docs = await loop.run_in_executor(None, loader.load)

            pages = []
            for doc in docs:
                text = doc.page_content
                # PyPDFLoader page index is 0-indexed, so we add 1 for user-facing page numbering
                page_num = doc.metadata.get("page", 0) + 1
                if text.strip():
                    pages.append({"text": text, "page": page_num})
            return pages
        except Exception as e:
            logger.error("PDF extraction failed using PyPDFLoader", file_path=str(file_path), error=str(e))
            raise

    async def _extract_docx(self, file_path: Path) -> list[dict]:
        """Extract text from DOCX using python-docx."""
        try:
            from docx import Document

            doc = Document(str(file_path))
            full_text = "\n".join(
                para.text for para in doc.paragraphs if para.text.strip()
            )
            return [{"text": full_text, "page": None}]
        except Exception as e:
            logger.error("DOCX extraction failed", error=str(e))
            raise

    async def _extract_txt(self, file_path: Path) -> list[dict]:
        """Extract text from plain text files."""
        try:
            text = file_path.read_text(encoding="utf-8", errors="replace")
            return [{"text": text, "page": None}]
        except Exception as e:
            logger.error("TXT extraction failed", error=str(e))
            raise

    def _split_pages_into_chunks(
        self,
        pages: list[dict],
        document_id: str,
        filename: str,
    ) -> list[DocumentChunk]:
        """Split page texts into overlapping chunks."""
        chunks = []
        chunk_index = 0

        for page_data in pages:
            text = page_data["text"]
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
                        )
                    )
                    chunk_index += 1

        return chunks
