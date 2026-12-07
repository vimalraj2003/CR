"""Approval workflow endpoints."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.middleware.auth import get_current_user, require_permissions
from app.models.user import User
from app.models.approval import (
    ApprovalTemplate, ApprovalTemplateStage,
    ApprovalInstance, ApprovalStage, StageStatus,
)
from app.schemas.approval import (
    TemplateCreate, TemplateOut,
    ApprovalInstanceOut, ApprovalStageOut,
    ApproveRequest, RejectRequest, DelegateRequest,
    RequestInfoRequest, OverrideRequest,
)
from app.services.workflow_engine import (
    approve_stage, reject_stage, delegate_stage,
    request_info, escalate_overdue,
)
from app.services.audit_service import log_action

router = APIRouter()


# ---- Template Management ----

@router.post("/templates", response_model=TemplateOut, status_code=201)
async def create_template(
    data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:templates")),
):
    template = ApprovalTemplate(
        name=data.name,
        category=data.category,
        is_default=data.is_default,
    )
    db.add(template)
    await db.flush()

    for idx, stage_data in enumerate(data.stages, 1):
        stage = ApprovalTemplateStage(
            template_id=template.id,
            stage_order=idx,
            stage_name=stage_data.stage_name,
            approver_type=stage_data.approver_type,
            approver_value=stage_data.approver_value,
            is_parallel=stage_data.is_parallel,
            sla_hours=stage_data.sla_hours,
            auto_escalate_to=stage_data.auto_escalate_to,
        )
        db.add(stage)

    await db.commit()

    # Reload with stages
    result = await db.execute(
        select(ApprovalTemplate)
        .where(ApprovalTemplate.id == template.id)
        .options(selectinload(ApprovalTemplate.stages))
    )
    return result.scalar_one()


@router.get("/templates", response_model=list[TemplateOut])
async def list_templates(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ApprovalTemplate)
        .where(ApprovalTemplate.deleted_at == None)
        .options(selectinload(ApprovalTemplate.stages))
    )
    return result.scalars().all()


# ---- Approval Actions ----

@router.get("/queue", response_model=list[ApprovalStageOut])
async def get_my_approval_queue(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get stages pending the current user's approval."""
    from sqlalchemy import or_
    result = await db.execute(
        select(ApprovalStage).where(
            ApprovalStage.status == StageStatus.IN_PROGRESS,
            or_(
                ApprovalStage.assigned_to == current_user.id,
                ApprovalStage.delegated_to == current_user.id,
            ),
        ).order_by(ApprovalStage.started_at)
    )
    return result.scalars().all()


@router.get("/instances/{cr_id}", response_model=ApprovalInstanceOut)
async def get_approval_instance(
    cr_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ApprovalInstance)
        .where(ApprovalInstance.cr_id == cr_id)
        .options(selectinload(ApprovalInstance.stages))
    )
    instance = result.scalar_one_or_none()
    if not instance:
        raise HTTPException(status_code=404, detail="Approval instance not found")
    return instance


@router.post("/stages/{stage_id}/approve", response_model=ApprovalStageOut)
async def approve(
    stage_id: UUID,
    data: ApproveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        stage = await approve_stage(db, stage_id, current_user, data.comments)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return stage


@router.post("/stages/{stage_id}/reject", response_model=ApprovalStageOut)
async def reject(
    stage_id: UUID,
    data: RejectRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        stage = await reject_stage(db, stage_id, current_user, data.comments)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return stage


@router.post("/stages/{stage_id}/delegate", response_model=ApprovalStageOut)
async def delegate(
    stage_id: UUID,
    data: DelegateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        stage = await delegate_stage(db, stage_id, current_user, data.delegate_to)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return stage


@router.post("/stages/{stage_id}/request-info", response_model=ApprovalStageOut)
async def request_more_info(
    stage_id: UUID,
    data: RequestInfoRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        stage = await request_info(db, stage_id, current_user, data.message)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return stage


@router.post("/stages/{stage_id}/override", response_model=ApprovalStageOut)
async def admin_override(
    stage_id: UUID,
    data: OverrideRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:override")),
):
    """Admin override — force approve or reject a stage."""
    stage = await db.get(ApprovalStage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")

    if data.action == "approve":
        try:
            stage = await approve_stage(db, stage_id, current_user, f"[ADMIN OVERRIDE] {data.reason}")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    elif data.action == "reject":
        try:
            stage = await reject_stage(db, stage_id, current_user, f"[ADMIN OVERRIDE] {data.reason}")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    await log_action(
        db, actor_id=current_user.id, action="admin.override",
        entity_type="approval_stage", entity_id=stage_id,
        payload={"action": data.action, "reason": data.reason},
    )
    await db.commit()
    return stage
