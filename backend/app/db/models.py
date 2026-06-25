"""SQLAlchemy database models."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def get_utc_now() -> datetime:
    """Returns current UTC time with timezone offset."""
    return datetime.now(timezone.utc)


class User(Base):
    """SQLAlchemy model representing a system user."""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    full_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_utc_now,
        onupdate=get_utc_now,
        nullable=False,
    )


class DocumentMetadataModel(Base):
    """SQLAlchemy model representing document metadata stored in PostgreSQL."""

    __tablename__ = "document_metadata"

    document_id: Mapped[str] = mapped_column(
        String(255),
        primary_key=True,
        index=True,
    )
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(512), nullable=True)
    keywords: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    page_count: Mapped[int] = mapped_column(default=0, nullable=False)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    file_size: Mapped[int] = mapped_column(nullable=False)
    upload_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_utc_now,
        nullable=False,
    )

    summary_executive: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_topics: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_action_items: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_terms: Mapped[str | None] = mapped_column(Text, nullable=True)


class ResearchAnalysisModel(Base):
    """SQLAlchemy model representing structured research paper analysis."""

    __tablename__ = "research_analyses"

    document_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("document_metadata.document_id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    authors: Mapped[str | None] = mapped_column(Text, nullable=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list
    methodology: Mapped[str | None] = mapped_column(Text, nullable=True)
    dataset: Mapped[str | None] = mapped_column(Text, nullable=True)
    sample_size: Mapped[str | None] = mapped_column(Text, nullable=True)
    models_used: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list
    evaluation_metrics: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list
    results: Mapped[str | None] = mapped_column(Text, nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    future_work: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=get_utc_now,
        nullable=False,
    )
