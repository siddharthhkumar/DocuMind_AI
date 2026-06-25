"""
Health Check Endpoint
Returns service status and version info.
"""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    timestamp: datetime
    services: dict[str, str]


@router.get("/health", response_model=HealthResponse, summary="Health Check")
async def health_check() -> HealthResponse:
    """
    Check the health status of the DocuMind AI service.
    Returns service version, environment, and component statuses.
    """
    settings = get_settings()

    # Check ChromaDB connectivity
    chroma_status = "ok"
    try:
        from app.services.vector_store import get_vector_store
        vs = get_vector_store()
        _ = vs.total_chunks
    except Exception as e:
        chroma_status = f"error: {str(e)}"

    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.utcnow(),
        services={
            "chromadb": chroma_status,
            "gemini": "configured" if settings.gemini_api_key else "not_configured",
            "embeddings": "ready",
        },
    )
