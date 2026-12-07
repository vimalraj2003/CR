"""Change Request CRUD endpoints."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user, require_permissions
from app.models.user import User
from app.models.change_request import CRStatus
from app.schemas.change_request import (
    CRCreate, CRUpdate, CROut, CRListOut, CRListParams,
    CommentCreate, CommentOut, AttachmentOut, HistoryOut,
)
from app.services.cr_service import (
    create_cr, get_cr, list_crs, update_cr,
    submit_cr, cancel_cr, add_comment, get_history,
)

router = APIRouter()


@router.post("", response_model=CROut, status_code=201)
async def create_change_request(
    data: CRCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await create_cr(db, data, current_user)
    await db.commit()
    return await get_cr(db, cr.id)


@router.get("", response_model=CRListOut)
async def list_change_requests(
    status: str = Query(None),
    application_id: UUID = Query(None),
    requester_id: UUID = Query(None),
    category: str = Query(None),
    priority: str = Query(None),
    search: str = Query(None),
    cursor: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    params = CRListParams(
        status=status,
        application_id=application_id,
        requester_id=requester_id,
        category=category,
        priority=priority,
        search=search,
        cursor=cursor,
        limit=limit,
    )
    items, total = await list_crs(db, params, current_user)
    next_cursor = str(items[-1].id) if items and len(items) == limit else None
    return CRListOut(items=items, total=total, next_cursor=next_cursor)


@router.get("/{cr_id}", response_model=CROut)
async def get_change_request(
    cr_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    return cr


@router.patch("/{cr_id}", response_model=CROut)
async def update_change_request(
    cr_id: UUID,
    data: CRUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    if cr.status not in (CRStatus.DRAFT, CRStatus.INFO_REQUESTED):
        raise HTTPException(status_code=400, detail="CR cannot be edited in current status")
    if cr.requester_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the requester can edit this CR")
    cr = await update_cr(db, cr, data, current_user)
    await db.commit()
    return await get_cr(db, cr.id)


@router.post("/{cr_id}/submit", response_model=CROut)
async def submit_change_request(
    cr_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    if cr.requester_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the requester can submit this CR")
    try:
        cr = await submit_cr(db, cr, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return await get_cr(db, cr.id)


@router.post("/{cr_id}/cancel", response_model=CROut)
async def cancel_change_request(
    cr_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    try:
        cr = await cancel_cr(db, cr, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await db.commit()
    return await get_cr(db, cr.id)


@router.post("/{cr_id}/comments", response_model=CommentOut, status_code=201)
async def create_comment(
    cr_id: UUID,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    comment = await add_comment(
        db, cr_id, current_user, data.body,
        parent_comment_id=data.parent_comment_id,
        is_internal=data.is_internal,
    )
    await db.commit()
    return comment


@router.get("/{cr_id}/history", response_model=list[HistoryOut])
async def get_cr_history(
    cr_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cr = await get_cr(db, cr_id)
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found")
    return await get_history(db, cr_id)
