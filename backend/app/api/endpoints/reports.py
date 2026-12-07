"""Reporting and analytics endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case

from app.core.database import get_db
from app.middleware.auth import get_current_user, require_permissions
from app.models.user import User
from app.models.change_request import ChangeRequest, CRStatus, CRPriority, CRCategory
from app.models.approval import ApprovalStage, StageStatus
from app.models.audit import AuditLog

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Overview stats for the dashboard."""
    # Total CRs by status
    status_counts = await db.execute(
        select(
            ChangeRequest.status,
            func.count(ChangeRequest.id),
        )
        .where(ChangeRequest.deleted_at == None)
        .group_by(ChangeRequest.status)
    )
    by_status = {row[0].value: row[1] for row in status_counts}

    # My pending approvals
    from sqlalchemy import or_
    pending_approvals = await db.execute(
        select(func.count(ApprovalStage.id)).where(
            ApprovalStage.status == StageStatus.IN_PROGRESS,
            or_(
                ApprovalStage.assigned_to == current_user.id,
                ApprovalStage.delegated_to == current_user.id,
            ),
        )
    )
    my_pending = pending_approvals.scalar()

    # My CRs
    my_crs = await db.execute(
        select(func.count(ChangeRequest.id)).where(
            ChangeRequest.requester_id == current_user.id,
            ChangeRequest.deleted_at == None,
        )
    )

    # Overdue stages
    now = datetime.now(timezone.utc)
    overdue = await db.execute(
        select(func.count(ApprovalStage.id)).where(
            ApprovalStage.status == StageStatus.IN_PROGRESS,
            ApprovalStage.sla_deadline != None,
            ApprovalStage.sla_deadline < now,
        )
    )

    return {
        "by_status": by_status,
        "my_pending_approvals": my_pending,
        "my_crs_total": my_crs.scalar(),
        "overdue_stages": overdue.scalar(),
    }


@router.get("/analytics")
async def get_analytics(
    period_start: datetime = Query(None),
    period_end: datetime = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("reports:view")),
):
    """Analytics breakdown for the given period."""
    query = select(ChangeRequest).where(ChangeRequest.deleted_at == None)
    if period_start:
        query = query.where(ChangeRequest.created_at >= period_start)
    if period_end:
        query = query.where(ChangeRequest.created_at <= period_end)

    # By category
    cat_result = await db.execute(
        select(ChangeRequest.category, func.count(ChangeRequest.id))
        .where(ChangeRequest.deleted_at == None)
        .group_by(ChangeRequest.category)
    )
    by_category = {row[0].value if row[0] else "unknown": row[1] for row in cat_result}

    # By priority
    pri_result = await db.execute(
        select(ChangeRequest.priority, func.count(ChangeRequest.id))
        .where(ChangeRequest.deleted_at == None)
        .group_by(ChangeRequest.priority)
    )
    by_priority = {row[0].value if row[0] else "unknown": row[1] for row in pri_result}

    # Average time to approval (submitted to approved)
    avg_result = await db.execute(
        select(
            func.avg(
                func.extract("epoch", ChangeRequest.resolved_at) -
                func.extract("epoch", ChangeRequest.submitted_at)
            )
        ).where(
            ChangeRequest.status == CRStatus.APPROVED,
            ChangeRequest.submitted_at != None,
            ChangeRequest.resolved_at != None,
        )
    )
    avg_seconds = avg_result.scalar()
    avg_hours = round(avg_seconds / 3600, 1) if avg_seconds else None

    return {
        "by_category": by_category,
        "by_priority": by_priority,
        "avg_approval_hours": avg_hours,
    }


@router.get("/audit-log")
async def get_audit_log(
    entity_type: str = Query(None),
    entity_id: str = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:audit")),
):
    query = select(AuditLog)
    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.where(AuditLog.entity_id == entity_id)
    query = query.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)

    count_query = select(func.count(AuditLog.id))
    if entity_type:
        count_query = count_query.where(AuditLog.entity_type == entity_type)
    total_result = await db.execute(count_query)

    return {
        "items": result.scalars().all(),
        "total": total_result.scalar(),
    }
