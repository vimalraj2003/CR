"""Admin endpoints: application registry, system config."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select

from app.core.database import get_db
from app.middleware.auth import get_current_user, require_permissions
from app.models.user import User
from app.models.application import Application, WebhookSubscription
from app.models.change_request import ChangeRequest
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationUpdate
from app.services.audit_service import log_action

router = APIRouter()


# ---- Application Registry ----

@router.get("/applications", response_model=list[ApplicationOut])
async def list_applications(
    include_inactive: bool = False,
    db: AsyncSession = Depends(get_db),
    # Any signed-in user can read the list: it's needed to raise a CR.
    current_user: User = Depends(get_current_user),
):
    cr_count = (
        select(func.count(ChangeRequest.id))
        .where(ChangeRequest.application_id == Application.id)
        .correlate(Application)
        .scalar_subquery()
    )
    query = (
        select(Application, User.display_name, cr_count)
        .join(User, User.id == Application.owner_id)
        .where(Application.deleted_at == None)
        .order_by(Application.name)
    )
    if not include_inactive:
        query = query.where(Application.is_active == True)
    rows = (await db.execute(query)).all()
    return [_app_out(app, owner_name, count) for app, owner_name, count in rows]


@router.post("/applications", response_model=ApplicationOut, status_code=201)
async def create_application(
    data: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    owner = await _get_active_owner(db, data.owner_id)
    await _ensure_code_free(db, data.code)
    app = Application(
        name=data.name, code=data.code,
        description=(data.description or "").strip() or None,
        owner_id=owner.id, is_active=True,
    )
    db.add(app)
    await db.flush()
    await log_action(
        db, actor_id=current_user.id, action="application.created",
        entity_type="application", entity_id=app.id,
        payload={"name": app.name, "code": app.code},
    )
    await db.commit()
    await db.refresh(app)
    return _app_out(app, owner.display_name, 0)


@router.patch("/applications/{app_id}", response_model=ApplicationOut)
async def update_application(
    app_id: UUID,
    data: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    app = await db.get(Application, app_id)
    if not app or app.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Application not found")

    changes = data.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is not None:
        changes["name"] = changes["name"].strip()
        if not changes["name"]:
            raise HTTPException(status_code=422, detail="Name is required")
    if changes.get("code") and changes["code"] != app.code:
        await _ensure_code_free(db, changes["code"])
    if changes.get("owner_id"):
        await _get_active_owner(db, changes["owner_id"])
    if "description" in changes:
        changes["description"] = (changes["description"] or "").strip() or None

    for field, value in changes.items():
        if value is not None or field == "description":
            setattr(app, field, value)

    await log_action(
        db, actor_id=current_user.id, action="application.updated",
        entity_type="application", entity_id=app.id,
        payload={k: str(v) for k, v in changes.items()},
    )
    await db.commit()
    await db.refresh(app)

    owner = await db.get(User, app.owner_id)
    count = await db.scalar(
        select(func.count(ChangeRequest.id)).where(ChangeRequest.application_id == app.id)
    )
    return _app_out(app, owner.display_name if owner else None, count or 0)


def _app_out(app: Application, owner_name, cr_count) -> ApplicationOut:
    return ApplicationOut(
        id=app.id, name=app.name, code=app.code, description=app.description,
        owner_id=app.owner_id, owner_name=owner_name, is_active=app.is_active,
        cr_count=cr_count or 0, created_at=app.created_at, updated_at=app.updated_at,
    )


async def _get_active_owner(db: AsyncSession, owner_id: UUID) -> User:
    owner = await db.get(User, owner_id)
    if not owner or not owner.is_active or owner.deleted_at is not None:
        raise HTTPException(status_code=400, detail="Owner must be an active user")
    return owner


async def _ensure_code_free(db: AsyncSession, code: str) -> None:
    taken = await db.scalar(select(Application.id).where(Application.code == code))
    if taken:
        raise HTTPException(status_code=409, detail=f"Application code '{code}' is already in use")


# ---- Webhooks ----

@router.get("/applications/{app_id}/webhooks")
async def list_webhooks(
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    result = await db.execute(
        select(WebhookSubscription)
        .where(WebhookSubscription.application_id == app_id)
    )
    return result.scalars().all()


@router.post("/applications/{app_id}/webhooks", status_code=201)
async def create_webhook(
    app_id: UUID,
    event_type: str,
    url: str,
    secret: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    webhook = WebhookSubscription(
        application_id=app_id,
        event_type=event_type,
        url=url,
        secret=secret,
    )
    db.add(webhook)
    await db.commit()
    return webhook
