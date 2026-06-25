"""Document Metadata Service.

Extracts Title, Author, Subject, Keywords, Page Count, and Language from PDF,
DOCX, and TXT files, persisting the data in PostgreSQL and returning structured
Pydantic models.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.db.models import DocumentMetadataModel
from app.db.session import AsyncSessionLocal

logger = structlog.get_logger(__name__)


# ── Data Models ───────────────────────────────────────────────────────


class ExtractedDocumentMetadata(BaseModel):
    """Structured Pydantic model for extracted document metadata."""

    document_id: str = Field(..., description="Unique document ID")
    title: Optional[str] = Field(None, description="Document title")
    author: Optional[str] = Field(None, description="Document author")
    subject: Optional[str] = Field(None, description="Document subject")
    keywords: Optional[str] = Field(None, description="Document keywords")
    page_count: int = Field(0, description="Total page count")
    language: Optional[str] = Field("en", description="Detected language code")
    file_size: int = Field(..., description="File size in bytes")
    upload_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of upload",
    )

    # AI summary properties
    summary_executive: Optional[str] = Field(None, description="Executive summary")
    summary_topics: list[str] = Field(default_factory=list, description="Key topics")
    summary_findings: list[str] = Field(default_factory=list, description="Important findings")
    summary_action_items: list[str] = Field(default_factory=list, description="Action items")
    summary_terms: list[str] = Field(default_factory=list, description="Frequently mentioned terms")

    model_config = {"from_attributes": True}


# ── Language Detection Heuristic ──────────────────────────────────────


def detect_text_language(text: str) -> Optional[str]:
    """Lightweight heuristic to detect language based on common stop words.

    Supports English, Spanish, French, and German.

    Args:
        text: Sample document text.

    Returns:
        The detected language code (e.g. 'en', 'es', 'fr', 'de').
    """
    if not text:
        return None

    words = set(text.lower().split()[:200])
    stops: Dict[str, set] = {
        "en": {"the", "and", "to", "of", "in", "is", "that", "it"},
        "es": {"el", "la", "los", "las", "y", "en", "un", "una", "de", "que"},
        "fr": {"le", "la", "les", "et", "en", "un", "une", "de", "que", "est"},
        "de": {"der", "die", "das", "und", "ist", "in", "zu", "den", "ein", "eine"},
    }

    scores = {}
    for lang, stop_set in stops.items():
        scores[lang] = len(words.intersection(stop_set))

    max_lang, max_score = max(scores.items(), key=lambda item: item[1])
    if max_score > 1:
        return max_lang
    return "en"


# ── Metadata Extraction ───────────────────────────────────────────────


def extract_metadata(file_path: Path, document_id: str) -> ExtractedDocumentMetadata:
    """Extract metadata from a document file (PDF, DOCX, or TXT).

    Args:
        file_path: Absolute path to the file.
        document_id: Unique string identifier for the document.

    Returns:
        ExtractedDocumentMetadata Pydantic model.

    Raises:
        FileNotFoundError: If the file path does not exist.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    filename = file_path.name
    file_size = file_path.stat().st_size
    upload_timestamp = datetime.now(timezone.utc)

    # Defaults
    title = filename
    author = None
    subject = None
    keywords = None
    page_count = 1
    language = "en"

    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(str(file_path))
            page_count = doc.page_count
            meta = doc.metadata or {}

            title = meta.get("title") or title
            author = meta.get("author") or None
            subject = meta.get("subject") or None
            keywords = meta.get("keywords") or None
            language = meta.get("language") or None

            # Simple fallback check for language if not in metadata
            if not language:
                first_page_text = ""
                if page_count > 0:
                    first_page_text = doc[0].get_text()
                language = detect_text_language(first_page_text)

            doc.close()
        except Exception as e:
            logger.warning(
                "Failed to extract metadata via PyMuPDF",
                file=filename,
                error=str(e),
            )

    elif suffix == ".docx":
        try:
            from docx import Document

            doc = Document(str(file_path))
            meta = doc.core_properties

            title = meta.title or title
            author = meta.author or None
            subject = meta.subject or None
            keywords = meta.keywords or None
            language = meta.language or None

            if not language:
                paragraphs_text = "\n".join([p.text for p in doc.paragraphs[:10]])
                language = detect_text_language(paragraphs_text)
        except Exception as e:
            logger.warning(
                "Failed to extract metadata via python-docx",
                file=filename,
                error=str(e),
            )

    elif suffix == ".txt":
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            language = detect_text_language(text)
        except Exception as e:
            logger.warning(
                "Failed to read language metadata for txt file",
                file=filename,
                error=str(e),
            )

    return ExtractedDocumentMetadata(
        document_id=document_id,
        title=title,
        author=author,
        subject=subject,
        keywords=keywords,
        page_count=page_count,
        language=language or "en",
        file_size=file_size,
        upload_timestamp=upload_timestamp,
    )


# ── Database Operations ───────────────────────────────────────────────


async def store_metadata(
    extracted: ExtractedDocumentMetadata,
    session: Optional[AsyncSession] = None,
) -> None:
    """Store extracted document metadata inside PostgreSQL.

    Args:
        extracted: The ExtractedDocumentMetadata Pydantic model.
        session: Optional AsyncSession database session.
    """
    logger.info("Storing document metadata", document_id=extracted.document_id)
    if session is not None:
        await _store_metadata_impl(session, extracted)
    else:
        async with AsyncSessionLocal() as local_session:
            await _store_metadata_impl(local_session, extracted)


async def _store_metadata_impl(
    session: AsyncSession,
    extracted: ExtractedDocumentMetadata,
) -> None:
    try:
        stmt = select(DocumentMetadataModel).where(
            DocumentMetadataModel.document_id == extracted.document_id
        )
        result = await session.execute(stmt)
        db_meta = result.scalar_one_or_none()

        if db_meta:
            # Update existing record
            db_meta.title = extracted.title
            db_meta.author = extracted.author
            db_meta.subject = extracted.subject
            db_meta.keywords = extracted.keywords
            db_meta.page_count = extracted.page_count
            db_meta.language = extracted.language
            db_meta.file_size = extracted.file_size
            db_meta.upload_timestamp = extracted.upload_timestamp
            db_meta.summary_executive = extracted.summary_executive
            db_meta.summary_topics = json.dumps(extracted.summary_topics) if extracted.summary_topics else None
            db_meta.summary_findings = json.dumps(extracted.summary_findings) if extracted.summary_findings else None
            db_meta.summary_action_items = json.dumps(extracted.summary_action_items) if extracted.summary_action_items else None
            db_meta.summary_terms = json.dumps(extracted.summary_terms) if extracted.summary_terms else None
        else:
            # Insert new record
            db_meta = DocumentMetadataModel(
                document_id=extracted.document_id,
                title=extracted.title,
                author=extracted.author,
                subject=extracted.subject,
                keywords=extracted.keywords,
                page_count=extracted.page_count,
                language=extracted.language,
                file_size=extracted.file_size,
                upload_timestamp=extracted.upload_timestamp,
                summary_executive=extracted.summary_executive,
                summary_topics=json.dumps(extracted.summary_topics) if extracted.summary_topics else None,
                summary_findings=json.dumps(extracted.summary_findings) if extracted.summary_findings else None,
                summary_action_items=json.dumps(extracted.summary_action_items) if extracted.summary_action_items else None,
                summary_terms=json.dumps(extracted.summary_terms) if extracted.summary_terms else None,
            )
            session.add(db_meta)

        await session.commit()
        logger.info(
            "Successfully stored document metadata",
            document_id=extracted.document_id,
        )
    except Exception as e:
        logger.error(
            "Failed to store document metadata",
            document_id=extracted.document_id,
            error=str(e),
        )
        await session.rollback()
        raise


async def get_metadata(
    document_id: str,
    session: Optional[AsyncSession] = None,
) -> Optional[ExtractedDocumentMetadata]:
    """Retrieve document metadata from PostgreSQL.

    Args:
        document_id: Unique string identifier for the document.
        session: Optional AsyncSession database session.

    Returns:
        The Pydantic ExtractedDocumentMetadata if found, else None.
    """
    logger.debug("Retrieving document metadata", document_id=document_id)
    if session is not None:
        return await _get_metadata_impl(session, document_id)
    else:
        async with AsyncSessionLocal() as local_session:
            return await _get_metadata_impl(local_session, document_id)


async def _get_metadata_impl(
    session: AsyncSession,
    document_id: str,
) -> Optional[ExtractedDocumentMetadata]:
    try:
        stmt = select(DocumentMetadataModel).where(
            DocumentMetadataModel.document_id == document_id
        )
        result = await session.execute(stmt)
        db_meta = result.scalar_one_or_none()

        if db_meta:
            summary_executive = None
            if isinstance(db_meta.summary_executive, str):
                summary_executive = db_meta.summary_executive

            topics = []
            if isinstance(db_meta.summary_topics, str):
                try:
                    topics = json.loads(db_meta.summary_topics)
                except Exception:
                    pass

            findings = []
            if isinstance(db_meta.summary_findings, str):
                try:
                    findings = json.loads(db_meta.summary_findings)
                except Exception:
                    pass

            action_items = []
            if isinstance(db_meta.summary_action_items, str):
                try:
                    action_items = json.loads(db_meta.summary_action_items)
                except Exception:
                    pass

            terms = []
            if isinstance(db_meta.summary_terms, str):
                try:
                    terms = json.loads(db_meta.summary_terms)
                except Exception:
                    pass

            return ExtractedDocumentMetadata(
                document_id=db_meta.document_id,
                title=db_meta.title,
                author=db_meta.author,
                subject=db_meta.subject,
                keywords=db_meta.keywords,
                page_count=db_meta.page_count,
                language=db_meta.language or "en",
                file_size=db_meta.file_size,
                upload_timestamp=db_meta.upload_timestamp,
                summary_executive=summary_executive,
                summary_topics=topics,
                summary_findings=findings,
                summary_action_items=action_items,
                summary_terms=terms,
            )
        return None
    except Exception as e:
        logger.error(
            "Failed to retrieve document metadata",
            document_id=document_id,
            error=str(e),
        )
        raise


async def delete_metadata(
    document_id: str,
    session: Optional[AsyncSession] = None,
) -> None:
    """Delete document metadata from PostgreSQL.

    Args:
        document_id: Unique string identifier for the document.
        session: Optional AsyncSession database session.
    """
    logger.info("Deleting document metadata", document_id=document_id)
    if session is not None:
        await _delete_metadata_impl(session, document_id)
    else:
        async with AsyncSessionLocal() as local_session:
            await _delete_metadata_impl(local_session, document_id)


async def _delete_metadata_impl(
    session: AsyncSession,
    document_id: str,
) -> None:
    try:
        stmt = select(DocumentMetadataModel).where(
            DocumentMetadataModel.document_id == document_id
        )
        result = await session.execute(stmt)
        db_meta = result.scalar_one_or_none()
        if db_meta:
            await session.delete(db_meta)
            await session.commit()
            logger.info(
                "Deleted document metadata from PostgreSQL",
                document_id=document_id,
            )
    except Exception as e:
        logger.error(
            "Failed to delete document metadata",
            document_id=document_id,
            error=str(e),
        )
        await session.rollback()
        raise
