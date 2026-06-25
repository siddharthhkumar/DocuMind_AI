"""
DocuMind AI — FastAPI Application Entry Point
"""

import time
import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.config import get_settings
from app.core.logging import configure_logging
from app.core.security import setup_security

logger = structlog.get_logger(__name__)


# ── Lifespan ──────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    settings = get_settings()
    configure_logging(settings.log_level)

    logger.info(
        "DocuMind AI starting up",
        version=settings.app_version,
        environment=settings.app_env,
        model=settings.gemini_model,
    )

    # Pre-warm services
    try:
        from app.services.vector_store import get_vector_store
        vs = get_vector_store()
        logger.info("ChromaDB connected", total_chunks=vs.total_chunks)
    except Exception as e:
        logger.warning("ChromaDB pre-warm failed", error=str(e))

    # Initialize database tables
    try:
        from app.db.base import Base
        from app.db.models import User
        from app.db.session import engine
        
        logger.info("Initializing database tables...")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            # Safe schema migration for summary columns
            for col_name in [
                "summary_executive",
                "summary_topics",
                "summary_findings",
                "summary_action_items",
                "summary_terms",
            ]:
                try:
                    from sqlalchemy import text
                    await conn.execute(
                        text(f"ALTER TABLE document_metadata ADD COLUMN IF NOT EXISTS {col_name} TEXT;")
                    )
                except Exception as ex:
                    logger.warning(
                        f"Failed to add column {col_name} dynamically on startup",
                        error=str(ex),
                    )
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.warning("Database tables initialization failed (is PostgreSQL running?)", error=str(e))

    yield

    logger.info("DocuMind AI shutting down")


# ── Application ───────────────────────────────────────────────

def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()

    app = FastAPI(
        title="DocuMind AI API",
        description="""
## 🧠 DocuMind AI

Intelligent document analysis and Q&A powered by:
- **Gemini 2.5 Flash** for AI reasoning
- **HuggingFace Embeddings** for semantic search
- **ChromaDB** for vector storage

### Features
- Upload PDF, DOCX, TXT documents
- Ask natural language questions
- Get AI answers with source citations
- Real-time streaming responses
        """,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Middleware
    setup_security(app)
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Request ID & timing middleware
    @app.middleware("http")
    async def add_request_metadata(request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)

        process_time = round((time.time() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time}ms"
        structlog.contextvars.clear_contextvars()

        return response

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "error": str(exc)},
        )

    # Include API routes
    app.include_router(api_router)

    # Include chat router at root to support POST /chat
    from app.api.chat import router as chat_router
    app.include_router(chat_router)

    # Root redirect
    @app.get("/", include_in_schema=False)
    async def root():
        return {
            "name": "DocuMind AI API",
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()
