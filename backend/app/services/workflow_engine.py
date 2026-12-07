"""Multi-level approval workflow engine with sequential/parallel stages."""

from uuid import UUID
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.change_request import ChangeRequest, CRStatus
from app.models.approval import (
    ApprovalTemplate, ApprovalTemplateStage,
    ApprovalInstance, ApprovalStage,
    StageStatus, ApprovalOutcome, ApproverType,
)
from app.models.user import User
from app.services.audit_service import log_action


async def start_approval(
    db: AsyncSession, cr: ChangeRequest, actor: User
) -> ApprovalInstance:
    """Initiate the approval workflow for a submitted CR.

    Finds the matching template, creates an approval instance,
    materializes all stages, and activates the first stage(s).
    """
    # Find the right template: category-specific first, then default
    template = await _find_template(db, cr.category)
    if not template:
        raise ValueError("No approval template found for this category")

    # Create instance
    instance = ApprovalInstance(
        cr_id=cr.id,
        template_id=template.id,
        outcome=ApprovalOutcome.PENDING,
    )
    db.add(instance)
    await db.flush()

    # Load template stages
    result = await db.execute(
        select(ApprovalTemplateStage)
        .where(ApprovalTemplateStage.template_id == template.id)
        .order_by(ApprovalTemplateStage.stage_order)
    )
    template_stages = result.scalars().all()

    # Materialize stages
    for ts in template_stages:
        assigned_to = await _resolve_approver(db, ts, cr)
        sla_deadline = None
        if ts.sla_hours:
            sla_deadline = datetime.now(timezone.utc) + timedelta(hours=ts.sla_hours)

        stage = ApprovalStage(
            instance_id=instance.id,
            stage_order=ts.stage_order,
            stage_name=ts.stage_name,
            status=StageStatus.PENDING,
            assigned_to=assigned_to,
            sla_deadline=sla_deadline,
            is_parallel=ts.is_parallel,
            auto_escalate_to=ts.auto_escalate_to,
        )
        db.add(stage)

    await db.flush()

    # Activate the first stage(s)
    await _activate_next_stages(db, instance.id, stage_order=1)

    # Update CR status
    cr.status = CRStatus.IN_REVIEW
    cr.current_stage_id = instance.id

    await log_action(
        db, actor_id=actor.id, action="approval.started",
        entity_type="change_request", entity_id=cr.id,
        payload={"template": template.name, "instance_id": str(instance.id)},
    )
    await db.flush()
    return instance


async def approve_stage(
    db: AsyncSession, stage_id: UUID, user: User, comments: Optional[str] = None
) -> ApprovalStage:
    """Approve a single stage and advance the workflow."""
    stage = await _get_stage(db, stage_id)
    if not stage:
        raise ValueError("Approval stage not found")
    if stage.status != StageStatus.IN_PROGRESS:
        raise ValueError("Stage is not awaiting approval")
    if stage.assigned_to != user.id and stage.delegated_to != user.id:
        raise ValueError("You are not assigned to this stage")

    stage.status = StageStatus.APPROVED
    stage.decided_by = user.id
    stage.decided_at = datetime.now(timezone.utc)
    stage.comments = comments

    instance = await _get_instance(db, stage.instance_id)
    cr = await _get_cr_for_instance(db, instance)

    await log_action(
        db, actor_id=user.id, action="stage.approved",
        entity_type="approval_stage", entity_id=stage.id,
        payload={"cr_id": str(cr.id), "stage_order": stage.stage_order},
    )

    # Check if parallel peers are all done
    if stage.is_parallel:
        peers = await _get_parallel_peers(db, stage)
        if any(p.status == StageStatus.IN_PROGRESS for p in peers):
            await db.flush()
            return stage  # Wait for all parallel stages

    # Advance to next stage
    advanced = await _activate_next_stages(db, instance.id, stage.stage_order + 1)
    if not advanced:
        # No more stages — approval complete
        instance.outcome = ApprovalOutcome.APPROVED
        cr.status = CRStatus.APPROVED
        await log_action(
            db, actor_id=user.id, action="cr.approved",
            entity_type="change_request", entity_id=cr.id,
        )

    await db.flush()
    return stage


async def reject_stage(
    db: AsyncSession, stage_id: UUID, user: User, comments: str
) -> ApprovalStage:
    """Reject a stage — immediately rejects the entire CR."""
    stage = await _get_stage(db, stage_id)
    if not stage:
        raise ValueError("Approval stage not found")
    if stage.status != StageStatus.IN_PROGRESS:
        raise ValueError("Stage is not awaiting approval")
    if stage.assigned_to != user.id and stage.delegated_to != user.id:
        raise ValueError("You are not assigned to this stage")

    stage.status = StageStatus.REJECTED
    stage.decided_by = user.id
    stage.decided_at = datetime.now(timezone.utc)
    stage.comments = comments

    instance = await _get_instance(db, stage.instance_id)
    instance.outcome = ApprovalOutcome.REJECTED

    cr = await _get_cr_for_instance(db, instance)
    cr.status = CRStatus.REJECTED
    cr.resolved_at = datetime.now(timezone.utc)

    await log_action(
        db, actor_id=user.id, action="cr.rejected",
        entity_type="change_request", entity_id=cr.id,
        payload={"stage_order": stage.stage_order, "comments": comments},
    )
    await db.flush()
    return stage


async def delegate_stage(
    db: AsyncSession, stage_id: UUID, user: User, delegate_to: UUID
) -> ApprovalStage:
    """Delegate approval to another user."""
    stage = await _get_stage(db, stage_id)
    if not stage:
        raise ValueError("Approval stage not found")
    if stage.assigned_to != user.id:
        raise ValueError("You are not the assigned approver")
    if stage.status != StageStatus.IN_PROGRESS:
        raise ValueError("Stage is not awaiting approval")

    stage.delegated_to = delegate_to

    await log_action(
        db, actor_id=user.id, action="stage.delegated",
        entity_type="approval_stage", entity_id=stage.id,
        payload={"delegated_to": str(delegate_to)},
    )
    await db.flush()
    return stage


async def request_info(
    db: AsyncSession, stage_id: UUID, user: User, message: str
) -> ApprovalStage:
    """Request more information from the CR requester."""
    stage = await _get_stage(db, stage_id)
    if not stage:
        raise ValueError("Approval stage not found")
    if stage.status != StageStatus.IN_PROGRESS:
        raise ValueError("Stage is not awaiting approval")

    stage.status = StageStatus.INFO_REQUESTED
    stage.comments = message

    instance = await _get_instance(db, stage.instance_id)
    cr = await _get_cr_for_instance(db, instance)
    cr.status = CRStatus.INFO_REQUESTED

    await log_action(
        db, actor_id=user.id, action="stage.info_requested",
        entity_type="approval_stage", entity_id=stage.id,
        payload={"message": message},
    )
    await db.flush()
    return stage


async def escalate_overdue(db: AsyncSession) -> list[UUID]:
    """Check for overdue stages and escalate. Called by scheduler."""
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(ApprovalStage).where(
            ApprovalStage.status == StageStatus.IN_PROGRESS,
            ApprovalStage.sla_deadline != None,
            ApprovalStage.sla_deadline < now,
        )
    )
    overdue = result.scalars().all()
    escalated = []

    for stage in overdue:
        if stage.auto_escalate_to:
            stage.status = StageStatus.ESCALATED
            stage.escalated_to = stage.auto_escalate_to
            # Create new stage for the escalation target
            new_stage = ApprovalStage(
                instance_id=stage.instance_id,
                stage_order=stage.stage_order,
                stage_name=stage.stage_name,
                status=StageStatus.IN_PROGRESS,
                assigned_to=stage.auto_escalate_to,
                is_parallel=False,
            )
            db.add(new_stage)
            escalated.append(stage.id)

            instance = await _get_instance(db, stage.instance_id)
            cr = await _get_cr_for_instance(db, instance)
            cr.status = CRStatus.ESCALATED

    await db.flush()
    return escalated


# ---- Internal helpers ----

async def _find_template(db: AsyncSession, category: str) -> Optional[ApprovalTemplate]:
    """Find template matching category, or the default."""
    result = await db.execute(
        select(ApprovalTemplate).where(
            ApprovalTemplate.category == category,
            ApprovalTemplate.deleted_at == None,
        )
    )
    template = result.scalar_one_or_none()
    if not template:
        result = await db.execute(
            select(ApprovalTemplate).where(
                ApprovalTemplate.is_default == True,
                ApprovalTemplate.deleted_at == None,
            )
        )
        template = result.scalar_one_or_none()
    return template


async def _resolve_approver(
    db: AsyncSession, template_stage: ApprovalTemplateStage, cr: ChangeRequest
) -> UUID:
    """Resolve who the approver should be for a given template stage."""
    if template_stage.approver_type == ApproverType.USER:
        return UUID(template_stage.approver_value)
    elif template_stage.approver_type == ApproverType.ROLE:
        # Find the first active user with this role
        from app.models.user import Role
        result = await db.execute(
            select(User).join(Role).where(
                Role.name == template_stage.approver_value,
                User.is_active == True,
            ).limit(1)
        )
        user = result.scalar_one_or_none()
        if user:
            return user.id
        raise ValueError(f"No active user with role: {template_stage.approver_value}")
    elif template_stage.approver_type == ApproverType.MANAGER:
        # Look up the requester's department manager
        requester = await db.get(User, cr.requester_id)
        if requester and requester.department_id:
            from app.models.user import Department
            dept = await db.get(Department, requester.department_id)
            if dept and dept.manager_id:
                return dept.manager_id
        raise ValueError("Cannot resolve manager approver")
    elif template_stage.approver_type == ApproverType.APP_OWNER:
        from app.models.application import Application
        app = await db.get(Application, cr.application_id)
        if app:
            return app.owner_id
        raise ValueError("Application not found for app_owner resolution")
    else:
        raise ValueError(f"Unknown approver type: {template_stage.approver_type}")


async def _activate_next_stages(
    db: AsyncSession, instance_id: UUID, stage_order: int
) -> bool:
    """Activate stages at the given order. Returns True if any were activated."""
    result = await db.execute(
        select(ApprovalStage).where(
            ApprovalStage.instance_id == instance_id,
            ApprovalStage.stage_order == stage_order,
            ApprovalStage.status == StageStatus.PENDING,
        )
    )
    stages = result.scalars().all()
    if not stages:
        return False
    for s in stages:
        s.status = StageStatus.IN_PROGRESS
        s.started_at = datetime.now(timezone.utc)
    return True


async def _get_stage(db: AsyncSession, stage_id: UUID) -> Optional[ApprovalStage]:
    return await db.get(ApprovalStage, stage_id)


async def _get_instance(db: AsyncSession, instance_id: UUID) -> ApprovalInstance:
    return await db.get(ApprovalInstance, instance_id)


async def _get_cr_for_instance(db: AsyncSession, instance: ApprovalInstance) -> ChangeRequest:
    return await db.get(ChangeRequest, instance.cr_id)


async def _get_parallel_peers(db: AsyncSession, stage: ApprovalStage) -> list[ApprovalStage]:
    """Get all parallel stages at the same order level."""
    result = await db.execute(
        select(ApprovalStage).where(
            ApprovalStage.instance_id == stage.instance_id,
            ApprovalStage.stage_order == stage.stage_order,
            ApprovalStage.id != stage.id,
        )
    )
    return list(result.scalars().all())
