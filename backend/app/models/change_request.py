"""Change Request and related models."""

import uuid
import enum
from datetime import datetime
from sqlalchemy import (
    String, Text, Integer, BigInteger, ForeignKey, Boolean,
    DateTime, Enum as SAEnum, Index, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, TSVECTOR, JSONB, ARRAY
from app.core.database import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin


class CRStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTING = "implementing"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    INFO_REQUESTED = "info_requested"
    ESCALATED = "escalated"


class CRCategory(str, enum.Enum):
    BUG_FIX = "bug_fix"
    ENHANCEMENT = "enhancement"
    INFRASTRUCTURE = "infrastructure"
    SECURITY = "security"
    EMERGENCY = "emergency"


class CRPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ChangeRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "change_requests"

    cr_number: Mapped[int] = mapped_column(
        Integer, autoincrement=True, unique=True, nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requester_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("applications.id"), nullable=False
    )
    category: Mapped[CRCategory] = mapped_column(
        SAEnum(CRCategory, name="cr_category"), nullable=False
    )
    priority: Mapped[CRPriority] = mapped_column(
        SAEnum(CRPriority, name="cr_priority"), nullable=False, default=CRPriority.MEDIUM
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        SAEnum(RiskLevel, name="risk_level"), nullable=False, default=RiskLevel.MEDIUM
    )
    status: Mapped[CRStatus] = mapped_column(
        SAEnum(CRStatus, name="cr_status"), nullable=False, default=CRStatus.DRAFT
    )
    current_stage_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    # Impact details
    affected_systems: Mapped[list | None] = mapped_column(ARRAY(String), nullable=True)
    rollback_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    testing_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_window_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    change_window_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Full-text search vector
    search_vector: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)

    # Relationships
    requester: Mapped["User"] = relationship("User", foreign_keys=[requester_id])
    application: Mapped["Application"] = relationship(
        "Application", back_populates="change_requests"
    )
    attachments: Mapped[list["CRAttachment"]] = relationship(
        "CRAttachment", back_populates="change_request", cascade="all, delete-orphan"
    )
    comments: Mapped[list["CRComment"]] = relationship(
        "CRComment", back_populates="change_request", cascade="all, delete-orphan"
    )
    history: Mapped[list["CRHistory"]] = relationship(
        "CRHistory", back_populates="change_request", cascade="all, delete-orphan"
    )
    tags: Mapped[list["CRTag"]] = relationship(
        "CRTag", back_populates="change_request", cascade="all, delete-orphan"
    )
    approval_instance: Mapped["ApprovalInstance | None"] = relationship(
        "ApprovalInstance", back_populates="change_request", uselist=False
    )

    __table_args__ = (
        Index("ix_cr_status_app", "status", "application_id"),
        Index("ix_cr_requester_date", "requester_id", "submitted_at"),
        Index("ix_cr_search", "search_vector", postgresql_using="gin"),
    )


class CRAttachment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "cr_attachments"

    cr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("change_requests.id"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    change_request: Mapped["ChangeRequest"] = relationship(
        "ChangeRequest", back_populates="attachments"
    )
    uploader: Mapped["User"] = relationship("User")


class CRComment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "cr_comments"

    cr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("change_requests.id"), nullable=False
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    parent_comment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cr_comments.id"), nullable=True
    )
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False)

    change_request: Mapped["ChangeRequest"] = relationship(
        "ChangeRequest", back_populates="comments"
    )
    author: Mapped["User"] = relationship("User")
    replies: Mapped[list["CRComment"]] = relationship(
        "CRComment", back_populates="parent_comment"
    )
    parent_comment: Mapped["CRComment | None"] = relationship(
        "CRComment", remote_side="CRComment.id", back_populates="replies"
    )


class CRHistory(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "cr_history"

    cr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("change_requests.id"), nullable=False
    )
    changed_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    change_request: Mapped["ChangeRequest"] = relationship(
        "ChangeRequest", back_populates="history"
    )
    changed_by_user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_cr_history_cr_date", "cr_id", "changed_at"),
    )


class CRTag(Base, TimestampMixin):
    __tablename__ = "cr_tags"

    cr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("change_requests.id"), primary_key=True
    )
    tag: Mapped[str] = mapped_column(String(100), primary_key=True)

    change_request: Mapped["ChangeRequest"] = relationship(
        "ChangeRequest", back_populates="tags"
    )
