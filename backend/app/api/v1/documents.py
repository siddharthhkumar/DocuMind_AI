"""Documents API — Upload, List, Retrieve, Delete."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import List, Optional

import aiofiles
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.session import get_db
from app.models.document import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentMetadata,
    DocumentStatus,
    DocumentType,
    DocumentUploadResponse,
    DocumentUpdateRequest,
)
from app.services.document_processor import DocumentProcessorService
from app.services.vector_store import get_vector_store
from app.utils.file_utils import generate_document_id, safe_filename

router = APIRouter(prefix="/documents", tags=["Documents"])
logger = structlog.get_logger(__name__)

# In-memory document registry (production: use PostgreSQL or Redis)
_document_registry: dict[str, DocumentMetadata] = {}


def _get_registry_path() -> Path:
    """Path to JSON file storing document registry on disk."""
    settings = get_settings()
    return settings.upload_path / "registry.json"


def _load_registry() -> dict[str, DocumentMetadata]:
    """Load document registry from disk."""
    reg_path = _get_registry_path()
    if not reg_path.exists():
        return {}
    try:
        with open(reg_path, "r") as f:
            data = json.load(f)
        return {k: DocumentMetadata(**v) for k, v in data.items()}
    except Exception:
        return {}


def _save_registry(registry: dict[str, DocumentMetadata]) -> None:
    """Persist document registry to disk."""
    reg_path = _get_registry_path()
    with open(reg_path, "w") as f:
        json.dump(
            {k: v.model_dump(mode="json") for k, v in registry.items()},
            f,
            indent=2,
            default=str,
        )


def _get_registry() -> dict[str, DocumentMetadata]:
    """Get current registry, loading from disk if needed."""
    global _document_registry
    if not _document_registry:
        _document_registry = _load_registry()
    return _document_registry


# ── Background Task ───────────────────────────────────────────


async def _process_document_background(
    document_id: str,
    file_path: Path,
    filename: str,
) -> None:
    """Background task: extract text, embed, store in ChromaDB."""
    registry = _get_registry()

    try:
        processor = DocumentProcessorService()
        vector_store = get_vector_store()

        # Extract & chunk
        chunks = await processor.process_file(file_path, document_id, filename)

        # Embed & store
        chunk_count = await vector_store.add_chunks(chunks)

        # Generate structured summary using Gemini
        summary_executive = None
        summary_topics = []
        summary_findings = []
        summary_action_items = []
        summary_terms = []

        try:
            full_text = "\n\n".join(c.content for c in chunks)
            if full_text.strip():
                from app.services.llm_service import get_llm_service
                llm = get_llm_service()
                summary_data = await llm.generate_structured_summary(full_text)
                summary_executive = summary_data.executive_summary
                summary_topics = summary_data.key_topics
                summary_findings = summary_data.important_findings
                summary_action_items = summary_data.action_items
                summary_terms = summary_data.frequently_mentioned_terms
        except Exception as sum_err:
            logger.error("AI Summary generation failed in background task", document_id=document_id, error=str(sum_err))

        # Save summary fields to PostgreSQL metadata
        try:
            from app.services.document_metadata import get_metadata, store_metadata
            db_meta = await get_metadata(document_id)
            if db_meta:
                db_meta.summary_executive = summary_executive
                db_meta.summary_topics = summary_topics
                db_meta.summary_findings = summary_findings
                db_meta.summary_action_items = summary_action_items
                db_meta.summary_terms = summary_terms
                await store_metadata(db_meta)
        except Exception as db_err:
            logger.error("Failed to store generated summary to PostgreSQL in background task", document_id=document_id, error=str(db_err))

        # Update registry
        if document_id in registry:
            registry[document_id].chunk_count = chunk_count
            registry[document_id].status = DocumentStatus.READY
            registry[document_id].updated_at = datetime.now(timezone.utc)
            registry[document_id].summary_executive = summary_executive
            registry[document_id].summary_topics = summary_topics
            registry[document_id].summary_findings = summary_findings
            registry[document_id].summary_action_items = summary_action_items
            registry[document_id].summary_terms = summary_terms
            _save_registry(registry)

        logger.info(
            "Document processed and summarized successfully",
            document_id=document_id,
            chunks=chunk_count,
        )

    except Exception as e:
        logger.error(
            "Document processing failed", document_id=document_id, error=str(e)
        )
        if document_id in registry:
            registry[document_id].status = DocumentStatus.FAILED
            registry[document_id].updated_at = datetime.now(timezone.utc)
            _save_registry(registry)


# ── Endpoints ─────────────────────────────────────────────────


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload Document",
)
async def upload_document(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(
        ..., alias="file", description="PDF, DOCX, or TXT file(s)"
    ),
    title: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    tags: Optional[str] = Form(default="", description="Comma-separated tags"),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    """Upload documents for processing and indexing.

    Supports uploading multiple PDFs/files.
    Processing happens asynchronously in the background.
    """
    settings = get_settings()
    doc_metas = []

    for file in files:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        extension = Path(file.filename).suffix.lower().lstrip(".")
        if extension not in settings.allowed_extensions_list:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{extension}' not supported. Allowed: {settings.allowed_extensions_list}",
            )

        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {settings.max_upload_size_mb}MB",
            )

        # Save file to disk
        document_id = generate_document_id()
        safe_name = safe_filename(file.filename)
        stored_filename = f"{document_id}_{safe_name}"
        file_path = settings.upload_path / stored_filename

        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)

        # Extract & Store rich metadata to PostgreSQL
        try:
            from app.services.document_metadata import (
                extract_metadata,
                store_metadata,
            )

            extracted_meta = extract_metadata(file_path, document_id)
            await store_metadata(extracted_meta, session=db)
        except Exception as e:
            logger.error(
                "Metadata extraction and PostgreSQL storing failed",
                filename=file.filename,
                error=str(e),
            )
            # Safe fallback object
            from app.services.document_metadata import ExtractedDocumentMetadata

            extracted_meta = ExtractedDocumentMetadata(
                document_id=document_id,
                title=title or file.filename,
                author=None,
                subject=None,
                keywords=None,
                page_count=1,
                language="en",
                file_size=len(content),
                upload_timestamp=datetime.now(timezone.utc),
            )

        # Register document metadata
        tag_list = [t.strip() for t in (tags or "").split(",") if t.strip()]
        now = datetime.now(timezone.utc)
        doc_meta = DocumentMetadata(
            id=document_id,
            filename=stored_filename,
            original_filename=file.filename,
            document_type=DocumentType(extension),
            title=title or file.filename,
            description=description,
            tags=tag_list,
            file_size_bytes=len(content),
            chunk_count=0,
            status=DocumentStatus.PROCESSING,
            created_at=now,
            updated_at=now,
            # PostgreSQL rich metadata fields
            author=extracted_meta.author,
            subject=extracted_meta.subject,
            keywords=extracted_meta.keywords,
            page_count=extracted_meta.page_count,
            language=extracted_meta.language,
        )

        registry = _get_registry()
        registry[document_id] = doc_meta
        _save_registry(registry)

        # Trigger background processing
        background_tasks.add_task(
            _process_document_background, document_id, file_path, file.filename
        )
        doc_metas.append(doc_meta)
        logger.info(
            "Document upload accepted",
            document_id=document_id,
            filename=file.filename,
        )

    return DocumentUploadResponse(
        document=doc_metas[0],
        documents=doc_metas,
        message="Documents uploaded and processing started",
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List Documents",
)
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[DocumentStatus] = Query(
        default=None, alias="status"
    ),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    """List all uploaded documents with optional status filtering and pagination."""
    registry = _get_registry()
    docs = list(registry.values())

    if status_filter:
        docs = [d for d in docs if d.status == status_filter]

    docs.sort(key=lambda d: d.created_at, reverse=True)
    total = len(docs)
    start = (page - 1) * page_size
    paginated = docs[start : start + page_size]

    # Enrich from PostgreSQL metadata
    from app.services.document_metadata import get_metadata

    for doc in paginated:
        try:
            db_meta = await get_metadata(doc.id, session=db)
            if db_meta:
                doc.author = db_meta.author
                doc.subject = db_meta.subject
                doc.keywords = db_meta.keywords
                doc.page_count = db_meta.page_count
                doc.language = db_meta.language
        except Exception as e:
            logger.warning(
                "Failed to enrich document metadata on list query",
                document_id=doc.id,
                error=str(e),
            )

    return DocumentListResponse(
        documents=paginated,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentMetadata,
    summary="Get Document",
)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> DocumentMetadata:
    """Retrieve metadata for a specific document."""
    registry = _get_registry()
    if document_id not in registry:
        raise HTTPException(
            status_code=404, detail=f"Document '{document_id}' not found"
        )
    doc = registry[document_id]

    # Enrich from PostgreSQL metadata
    from app.services.document_metadata import get_metadata

    try:
        db_meta = await get_metadata(document_id, session=db)
        if db_meta:
            doc.author = db_meta.author
            doc.subject = db_meta.subject
            doc.keywords = db_meta.keywords
            doc.page_count = db_meta.page_count
            doc.language = db_meta.language
    except Exception as e:
        logger.warning(
            "Failed to enrich document metadata on retrieve query",
            document_id=document_id,
            error=str(e),
        )

    return doc


@router.patch(
    "/{document_id}",
    response_model=DocumentMetadata,
    summary="Update Document Metadata / Rename",
)
async def update_document(
    document_id: str,
    request: DocumentUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> DocumentMetadata:
    """Update document metadata fields (e.g. title/rename or description)."""
    registry = _get_registry()
    if document_id not in registry:
        raise HTTPException(
            status_code=404, detail=f"Document '{document_id}' not found"
        )
    doc = registry[document_id]

    if request.title is not None:
        doc.title = request.title
    if request.description is not None:
        doc.description = request.description

    doc.updated_at = datetime.now(timezone.utc)
    _save_registry(registry)

    # Update in PostgreSQL database
    from app.services.document_metadata import get_metadata, store_metadata
    try:
        db_meta = await get_metadata(document_id, session=db)
        if db_meta:
            if request.title is not None:
                db_meta.title = request.title
            await store_metadata(db_meta, session=db)
    except Exception as e:
        logger.warning(
            "Failed to update PostgreSQL metadata on document patch",
            document_id=document_id,
            error=str(e),
        )

    return doc


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete Document",
)
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> DocumentDeleteResponse:
    """Delete a document and all its vector embeddings from ChromaDB."""
    settings = get_settings()
    registry = _get_registry()

    if document_id not in registry:
        raise HTTPException(
            status_code=404, detail=f"Document '{document_id}' not found"
        )

    doc = registry[document_id]

    # Delete from vector store
    vector_store = get_vector_store()
    deleted_chunks = await vector_store.delete_document(document_id)

    # Delete from PostgreSQL metadata store
    from app.services.document_metadata import delete_metadata

    try:
        await delete_metadata(document_id, session=db)
    except Exception as e:
        logger.warning(
            "Failed to delete PostgreSQL metadata on document deletion",
            document_id=document_id,
            error=str(e),
        )

    # Delete file from disk
    file_path = settings.upload_path / doc.filename
    if file_path.exists():
        file_path.unlink()

    # Remove from registry
    del registry[document_id]
    _save_registry(registry)

    logger.info(
        "Document deleted",
        document_id=document_id,
        chunks_removed=deleted_chunks,
    )
    return DocumentDeleteResponse(id=document_id)
