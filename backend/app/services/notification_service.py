"""Notification service: in-app, email, and webhook dispatch."""

from uuid import UUID
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.audit import Notification, NotificationPreference
from app.models.change_request import ChangeRequest
from app.models.application import WebhookSubscription
from app.core.config import settings


async def notify_user(
    db: AsyncSession,
    user_id: UUID,
    cr_id: UUID,
    event_type: str,
    subject: str,
    body: str,
):
    """Send in-app notification and optionally email."""
    # Check user preferences
    pref = await _get_preference(db, user_id, event_type)

    # Always create in-app notification unless disabled
    if not pref or pref.in_app_enabled:
        notification = Notification(
            user_id=user_id,
            cr_id=cr_id,
            channel="in_app",
            event_type=event_type,
            subject=subject,
            body=body,
        )
        db.add(notification)

    # Send email if enabled
    if pref and pref.email_enabled:
        notification_email = Notification(
            user_id=user_id,
            cr_id=cr_id,
            channel="email",
            event_type=event_type,
            subject=subject,
            body=body,
        )
        db.add(notification_email)
        # Email sending would be handled by a background worker
        # that picks up channel="email" notifications

    await db.flush()


async def notify_approval_required(
    db: AsyncSession, approver_id: UUID, cr: ChangeRequest
):
    """Notify an approver that their review is needed."""
    await notify_user(
        db,
        user_id=approver_id,
        cr_id=cr.id,
        event_type="approval.required",
        subject=f"Approval required: CR-{cr.cr_number} - {cr.title}",
        body=f"Change request CR-{cr.cr_number} requires your approval.",
    )


async def notify_cr_status_change(
    db: AsyncSession, cr: ChangeRequest, new_status: str
):
    """Notify the requester of a status change."""
    await notify_user(
        db,
        user_id=cr.requester_id,
        cr_id=cr.id,
        event_type="cr.status_changed",
        subject=f"CR-{cr.cr_number} status: {new_status}",
        body=f"Your change request CR-{cr.cr_number} is now {new_status}.",
    )


async def dispatch_webhooks(
    db: AsyncSession, event_type: str, cr: ChangeRequest, payload: dict
):
    """Dispatch webhooks to subscribed applications."""
    if not cr.application_id:
        return

    result = await db.execute(
        select(WebhookSubscription).where(
            WebhookSubscription.application_id == cr.application_id,
            WebhookSubscription.event_type == event_type,
        )
    )
    subscriptions = result.scalars().all()

    # Webhook delivery would be handled by a background task queue
    # For now, record the intent
    for sub in subscriptions:
        notification = Notification(
            user_id=None,
            cr_id=cr.id,
            channel="webhook",
            event_type=event_type,
            subject=sub.url,
            body=str(payload),
        )
        db.add(notification)

    await db.flush()


async def get_user_notifications(
    db: AsyncSession, user_id: UUID, unread_only: bool = False, limit: int = 50
) -> list[Notification]:
    """Get notifications for a user."""
    query = select(Notification).where(
        Notification.user_id == user_id,
        Notification.channel == "in_app",
    )
    if unread_only:
        query = query.where(Notification.is_read == False)
    query = query.order_by(Notification.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def mark_read(db: AsyncSession, notification_id: UUID, user_id: UUID):
    """Mark a notification as read."""
    notif = await db.get(Notification, notification_id)
    if notif and notif.user_id == user_id:
        notif.is_read = True
        await db.flush()


async def mark_all_read(db: AsyncSession, user_id: UUID):
    """Mark all notifications as read for a user."""
    from sqlalchemy import update
    await db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read == False)
        .values(is_read=True)
    )
    await db.flush()


async def _get_preference(
    db: AsyncSession, user_id: UUID, event_type: str
) -> Optional[NotificationPreference]:
    result = await db.execute(
        select(NotificationPreference).where(
            NotificationPreference.user_id == user_id,
            NotificationPreference.event_type == event_type,
        )
    )
    return result.scalar_one_or_none()
