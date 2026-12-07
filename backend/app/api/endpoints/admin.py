"""Admin endpoints: application registry, system config."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.middleware.auth import require_permissions
from app.models.user import User
from app.models.application import Application, WebhookSubscription

router = APIRouter()


# ---- Application Registry ----

@router.get("/applications")
async def list_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    result = await db.execute(
        select(Application).where(Application.deleted_at == None)
        .order_by(Application.name)
    )
    return result.scalars().all()


@router.post("/applications", status_code=201)
async def create_application(
    name: str,
    code: str,
    owner_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    app = Application(name=name, code=code, owner_id=owner_id)
    db.add(app)
    await db.commit()
    return app


@router.patch("/applications/{app_id}")
async def update_application(
    app_id: UUID,
    name: str = None,
    owner_id: UUID = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:applications")),
):
    app = await db.get(Application, app_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    if name:
        app.name = name
    if owner_id:
        app.owner_id = owner_id
    await db.commit()
    return app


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
