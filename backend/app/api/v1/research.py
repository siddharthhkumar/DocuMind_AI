"""Research Paper Analysis API Router."""

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.config import get_settings
from app.db.session import get_db
from app.api.v1.documents import _get_registry
from app.models.research import ResearchAnalysisResponse
from app.services.document_processor import DocumentProcessorService
from app.services.llm_service import get_llm_service
from app.services.research_analysis import get_research_analysis, store_research_analysis

router = APIRouter(prefix="/research", tags=["Research Analysis"])
logger = structlog.get_logger(__name__)


@router.get(
    "/{document_id}",
    response_model=ResearchAnalysisResponse,
    summary="Get Research Paper Analysis",
)
async def get_paper_analysis(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> ResearchAnalysisResponse:
    """Retrieve structured scientific analysis for a specific research paper."""
    registry = _get_registry()
    if document_id not in registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found in registry",
        )

    analysis = await get_research_analysis(document_id, session=db)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research analysis not yet generated for document '{document_id}'",
        )

    return analysis


@router.post(
    "/{document_id}/analyze",
    response_model=ResearchAnalysisResponse,
    summary="Run Research Paper Analysis",
)
async def analyze_paper(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> ResearchAnalysisResponse:
    """Analyze a research paper using Gemini and cache the structured results in PostgreSQL."""
    registry = _get_registry()
    if document_id not in registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found in registry",
        )
    doc = registry[document_id]

    # Reconstruct text content of the paper from disk file
    try:
        settings = get_settings()
        file_path = settings.upload_path / doc.filename
        if not file_path.exists():
            raise FileNotFoundError("Document file not found on disk")

        processor = DocumentProcessorService()
        chunks = await processor.process_file(file_path, document_id, doc.original_filename)
        full_text = "\n\n".join(c.content for c in chunks)
        
        if not full_text.strip():
            raise ValueError("Extracted document text is empty")

    except Exception as parse_err:
        logger.error("Failed to parse paper text for scientific analysis", document_id=document_id, error=str(parse_err))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to extract text from document: {str(parse_err)}",
        )

    # Call Gemini scientific analysis model
    try:
        llm = get_llm_service()
        analysis_data = await llm.generate_research_analysis(full_text)
    except Exception as llm_err:
        logger.error("Gemini paper analysis generation failed", document_id=document_id, error=str(llm_err))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI model scientific extraction failed: {str(llm_err)}",
        )

    # Persist in PostgreSQL
    try:
        await store_research_analysis(document_id, analysis_data, session=db)
    except Exception as db_err:
        logger.error("Failed to store paper analysis in PostgreSQL", document_id=document_id, error=str(db_err))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist research findings: {str(db_err)}",
        )

    res = await get_research_analysis(document_id, session=db)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve generated research analysis",
        )

    return res
