"""Pydantic schemas for Approvals."""

from datetime import datetime
from uuid import UUID
from typing import Literal, Optional
from pydantic import BaseModel
from app.models.approval import ApproverType, StageStatus, ApprovalOutcome


# --- Templates ---
class TemplateStageBase(BaseModel):
    stage_order: int
    stage_name: str
    approver_type: ApproverType
    approver_value: str
    is_parallel: bool = False
    sla_hours: int = 24
    auto_escalate_to: Optional[UUID] = None

class TemplateStageCreate(TemplateStageBase):
    pass

class TemplateStageOut(TemplateStageBase):
    id: UUID
    model_config = {"from_attributes": True}


class TemplateBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: str
    is_default: bool = False

class TemplateCreate(TemplateBase):
    stages: list[TemplateStageCreate]

class TemplateOut(TemplateBase):
    id: UUID
    is_active: bool
    stages: list[TemplateStageOut] = []
    model_config = {"from_attributes": True}


# --- Approval Instances and Stages ---
class ApprovalStageOut(BaseModel):
    id: UUID
    instance_id: UUID
    stage_order: int
    stage_name: str
    status: StageStatus
    assigned_to: Optional[UUID] = None
    assigned_to_name: Optional[str] = None
    delegated_to: Optional[UUID] = None
    decided_by: Optional[UUID] = None
    decided_at: Optional[datetime] = None
    sla_deadline: Optional[datetime] = None
    is_parallel: bool
    comments: Optional[str] = None
    model_config = {"from_attributes": True}


class ApprovalInstanceOut(BaseModel):
    id: UUID
    cr_id: UUID
    template_id: UUID
    template_name: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    outcome: ApprovalOutcome
    stages: list[ApprovalStageOut] = []
    model_config = {"from_attributes": True}


# --- Actions ---
class ApproveRequest(BaseModel):
    comments: Optional[str] = None

class RejectRequest(BaseModel):
    comments: str

class DelegateRequest(BaseModel):
    delegate_to: UUID

class RequestInfoRequest(BaseModel):
    message: str

class OverrideRequest(BaseModel):
    action: Literal["approve", "reject"]
    reason: str
