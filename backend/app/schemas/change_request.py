"""Pydantic schemas for Change Requests."""

from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel
from app.models.change_request import CRStatus, CRCategory, CRPriority, RiskLevel


class CRBase(BaseModel):
    title: str
    description: str
    application_id: UUID
    category: CRCategory
    priority: CRPriority = CRPriority.MEDIUM
    risk_level: RiskLevel = RiskLevel.MEDIUM


class CRCreate(CRBase):
    affected_systems: Optional[list[str]] = None
    rollback_plan: Optional[str] = None
    testing_plan: Optional[str] = None
    change_window_start: Optional[datetime] = None
    change_window_end: Optional[datetime] = None
    tags: Optional[list[str]] = None
    submit: bool = False  # True to submit immediately, False to save as draft


class CRUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[CRCategory] = None
    priority: Optional[CRPriority] = None
    risk_level: Optional[RiskLevel] = None
    affected_systems: Optional[list[str]] = None
    rollback_plan: Optional[str] = None
    testing_plan: Optional[str] = None
    change_window_start: Optional[datetime] = None
    change_window_end: Optional[datetime] = None


class CROut(CRBase):
    id: UUID
    cr_number: int
    status: CRStatus
    requester_id: UUID
    current_stage_id: Optional[UUID] = None
    affected_systems: Optional[list[str]] = None
    rollback_plan: Optional[str] = None
    testing_plan: Optional[str] = None
    change_window_start: Optional[datetime] = None
    change_window_end: Optional[datetime] = None
    submitted_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    # Nested
    requester_name: Optional[str] = None
    application_name: Optional[str] = None
    tags: list[str] = []

    model_config = {"from_attributes": True}


class CRListOut(BaseModel):
    items: list[CROut]
    total: int
    cursor: Optional[str] = None


class CRListParams(BaseModel):
    status: Optional[CRStatus] = None
    application_id: Optional[UUID] = None
    requester_id: Optional[UUID] = None
    category: Optional[CRCategory] = None
    priority: Optional[CRPriority] = None
    search: Optional[str] = None
    limit: int = 25
    cursor: Optional[str] = None


# --- Comments ---
class CommentCreate(BaseModel):
    body: str
    parent_comment_id: Optional[UUID] = None
    is_internal: bool = False

class CommentOut(BaseModel):
    id: UUID
    cr_id: UUID
    author_id: UUID
    author_name: Optional[str] = None
    body: str
    parent_comment_id: Optional[UUID] = None
    is_internal: bool
    created_at: datetime
    model_config = {"from_attributes": True}


# --- Attachments ---
class AttachmentOut(BaseModel):
    id: UUID
    cr_id: UUID
    file_name: str
    content_type: str
    size_bytes: int
    uploaded_by: UUID
    created_at: datetime
    model_config = {"from_attributes": True}


# --- History ---
class HistoryOut(BaseModel):
    id: UUID
    cr_id: UUID
    changed_by: UUID
    changed_by_name: Optional[str] = None
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_at: datetime
    model_config = {"from_attributes": True}
