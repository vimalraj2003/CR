"""Approval template, instance, and stage models."""

import uuid
import enum
from datetime import datetime
from sqlalchemy import String, Text, Integer, Boolean, ForeignKey, DateTime, Enum as SAEnum, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin


class ApproverType(str, enum.Enum):
    ROLE = "role"
    USER = "user"
    DEPARTMENT = "department"
    MANAGER = "manager"  # requester's department manager
    APP_OWNER = "app_owner"  # owner of the CR's application


class StageStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    INFO_REQUESTED = "info_requested"
    SKIPPED = "skipped"


class ApprovalOutcome(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ApprovalTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_templates"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    stages: Mapped[list["ApprovalTemplateStage"]] = relationship(
        "ApprovalTemplateStage",
        back_populates="template",
        order_by="ApprovalTemplateStage.stage_order",
        cascade="all, delete-orphan",
    )


class ApprovalTemplateStage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_template_stages"

    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("approval_templates.id"), nullable=False
    )
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_name: Mapped[str] = mapped_column(String(200), nullable=False)
    approver_type: Mapped[ApproverType] = mapped_column(
        SAEnum(ApproverType, name="approver_type"), nullable=False
    )
    approver_value: Mapped[str] = mapped_column(String(255), nullable=False)
    is_parallel: Mapped[bool] = mapped_column(Boolean, default=False)
    sla_hours: Mapped[int] = mapped_column(Integer, default=24)
    auto_escalate_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    template: Mapped["ApprovalTemplate"] = relationship(
        "ApprovalTemplate", back_populates="stages"
    )


class ApprovalInstance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_instances"

    cr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("change_requests.id"), unique=True, nullable=False
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("approval_templates.id"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    outcome: Mapped[ApprovalOutcome] = mapped_column(
        SAEnum(ApprovalOutcome, name="approval_outcome"),
        default=ApprovalOutcome.PENDING,
        nullable=False,
    )

    change_request: Mapped["ChangeRequest"] = relationship(
        "ChangeRequest", back_populates="approval_instance"
    )
    template: Mapped["ApprovalTemplate"] = relationship("ApprovalTemplate")
    stages: Mapped[list["ApprovalStage"]] = relationship(
        "ApprovalStage",
        back_populates="instance",
        order_by="ApprovalStage.stage_order",
        cascade="all, delete-orphan",
    )


class ApprovalStage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_stages"

    instance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("approval_instances.id"), nullable=False
    )
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[StageStatus] = mapped_column(
        SAEnum(StageStatus, name="stage_status"),
        default=StageStatus.PENDING,
        nullable=False,
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    delegated_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sla_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_parallel: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_escalate_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    escalated_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    instance: Mapped["ApprovalInstance"] = relationship(
        "ApprovalInstance", back_populates="stages"
    )
    assignee: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_to])
    delegate: Mapped["User | None"] = relationship("User", foreign_keys=[delegated_to])
    decider: Mapped["User | None"] = relationship("User", foreign_keys=[decided_by])

    __table_args__ = (
        Index("ix_approval_stage_assignee_status", "assigned_to", "status"),
    )
