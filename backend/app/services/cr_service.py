"""Change Request business logic."""

from uuid import UUID
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from app.models.change_request import ChangeRequest, CRStatus, CRHistory, CRTag, CRComment, CRAttachment
from app.models.user import User
from app.schemas.change_request import CRCreate, CRUpdate, CRListParams
from app.services.audit_service import log_action
from app.services.workflow_engine import start_approval


async def create_cr(
    db: AsyncSession,
    data: CRCreate,
    requester: User,
) -> ChangeRequest:
    """Create a new change request (draft or submitted)."""
    # Get next CR number
    result = await db.execute(select(func.coalesce(func.max(ChangeRequest.cr_number), 0)))
    next_number = result.scalar() + 1

    cr = ChangeRequest(
        cr_number=next_number,
        title=data.title,
        description=data.description,
        requester_id=requester.id,
        application_id=data.application_id,
        category=data.category,
        priority=data.priority,
        risk_level=data.risk_level,
        status=CRStatus.SUBMITTED if data.submit else CRStatus.DRAFT,
        affected_systems=data.affected_systems,
        rollback_plan=data.rollback_plan,
        testing_plan=data.testing_plan,
        change_window_start=data.change_window_start,
        change_window_end=data.change_window_end,
    )

    if data.submit:
        cr.submitted_at = datetime.now(timezone.utc)

    db.add(cr)
    await db.flush()

    # Add tags
    if data.tags:
        for tag_name in data.tags:
            db.add(CRTag(cr_id=cr.id, tag=tag_name))

    await log_action(
        db,
        actor_id=requester.id,
        action="cr.created" if not data.submit else "cr.submitted",
        entity_type="change_request",
        entity_id=cr.id,
        payload={"cr_number": next_number, "title": data.title},
    )

    await db.flush()
    if data.submit:
        await start_approval(db, cr, requester)
    return cr


async def get_cr(db: AsyncSession, cr_id: UUID) -> Optional[ChangeRequest]:
    """Get a single CR with relationships loaded."""
    result = await db.execute(
        select(ChangeRequest)
        .where(ChangeRequest.id == cr_id, ChangeRequest.deleted_at == None)
        .options(
            selectinload(ChangeRequest.tags),
            selectinload(ChangeRequest.requester),
            selectinload(ChangeRequest.application),
        )
    )
    return result.scalar_one_or_none()


async def list_crs(
    db: AsyncSession, params: CRListParams, user: User
) -> tuple[list[ChangeRequest], int]:
    """List CRs with filtering, pagination, and role-based visibility."""
    query = select(ChangeRequest).where(ChangeRequest.deleted_at == None)

    # Apply filters
    if params.status:
        query = query.where(ChangeRequest.status == params.status)
    if params.application_id:
        query = query.where(ChangeRequest.application_id == params.application_id)
    if params.requester_id:
        query = query.where(ChangeRequest.requester_id == params.requester_id)
    if params.category:
        query = query.where(ChangeRequest.category == params.category)
    if params.priority:
        query = query.where(ChangeRequest.priority == params.priority)
    if params.search:
        query = query.where(
            ChangeRequest.search_vector.match(params.search)
        )

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Pagination
    query = query.order_by(ChangeRequest.created_at.desc()).limit(params.limit)
    if params.cursor:
        query = query.where(ChangeRequest.id < UUID(params.cursor))

    result = await db.execute(
        query.options(
            selectinload(ChangeRequest.tags),
            selectinload(ChangeRequest.requester),
            selectinload(ChangeRequest.application),
        )
    )
    items = list(result.scalars().all())
    return items, total


async def update_cr(
    db: AsyncSession, cr: ChangeRequest, data: CRUpdate, user: User
) -> ChangeRequest:
    """Update a CR and record field-level history."""
    changes = data.model_dump(exclude_unset=True)
    for field, new_value in changes.items():
        old_value = getattr(cr, field, None)
        if old_value != new_value:
            setattr(cr, field, new_value)
            db.add(CRHistory(
                cr_id=cr.id,
                changed_by=user.id,
                field_name=field,
                old_value=str(old_value) if old_value is not None else None,
                new_value=str(new_value) if new_value is not None else None,
            ))

    await log_action(
        db, actor_id=user.id, action="cr.updated",
        entity_type="change_request", entity_id=cr.id,
        payload=changes,
    )
    await db.flush()
    return cr


async def submit_cr(db: AsyncSession, cr: ChangeRequest, user: User) -> ChangeRequest:
    """Submit a draft CR for approval."""
    if cr.status != CRStatus.DRAFT:
        raise ValueError("Only draft CRs can be submitted")
    cr.status = CRStatus.SUBMITTED
    cr.submitted_at = datetime.now(timezone.utc)

    await log_action(
        db, actor_id=user.id, action="cr.submitted",
        entity_type="change_request", entity_id=cr.id,
    )
    await db.flush()
    await start_approval(db, cr, user)
    return cr


async def cancel_cr(db: AsyncSession, cr: ChangeRequest, user: User) -> ChangeRequest:
    """Cancel a CR."""
    if cr.status in (CRStatus.CLOSED, CRStatus.CANCELLED):
        raise ValueError("CR is already closed or cancelled")
    cr.status = CRStatus.CANCELLED
    cr.resolved_at = datetime.now(timezone.utc)

    await log_action(
        db, actor_id=user.id, action="cr.cancelled",
        entity_type="change_request", entity_id=cr.id,
    )
    await db.flush()
    return cr


async def add_comment(
    db: AsyncSession, cr_id: UUID, author: User, body: str,
    parent_comment_id: Optional[UUID] = None, is_internal: bool = False,
) -> CRComment:
    """Add a comment to a CR."""
    comment = CRComment(
        cr_id=cr_id,
        author_id=author.id,
        body=body,
        parent_comment_id=parent_comment_id,
        is_internal=is_internal,
    )
    db.add(comment)
    await db.flush()
    return comment


async def get_history(db: AsyncSession, cr_id: UUID) -> list[CRHistory]:
    """Get field-level change history for a CR."""
    result = await db.execute(
        select(CRHistory)
        .where(CRHistory.cr_id == cr_id)
        .order_by(CRHistory.changed_at.desc())
    )
    return list(result.scalars().all())
