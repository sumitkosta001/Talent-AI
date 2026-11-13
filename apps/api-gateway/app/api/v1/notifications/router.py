"""Notifications REST API Router.

Endpoints for user notifications, stats, read receipts, and deletion.
Prefix: /api/v1/notifications
"""

import logging
from typing import Annotated, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.notification import (
    NotificationResponse,
    NotificationStatsResponse,
    NotificationToggleReadRequest,
)
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=List[NotificationResponse],
    status_code=status.HTTP_200_OK,
    summary="List authenticated user notifications",
    description="Returns list of in-app notifications for the authenticated user, sorted newest first.",
    operation_id="list_user_notifications",
)
async def list_notifications(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    category: Optional[str] = Query(None, description="Optional category filter"),
    is_read: Optional[bool] = Query(None, description="Optional read status filter"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> List[NotificationResponse]:
    service = NotificationService(db)
    items = await service.get_user_notifications(
        user_id=current_user.id,
        category=category,
        is_read=is_read,
        limit=limit,
        offset=offset,
    )
    return [NotificationResponse.from_orm_model(n) for n in items]


@router.get(
    "/stats",
    response_model=NotificationStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get notification statistics",
    description="Returns aggregate counts (total, unread, read, today) for authenticated user.",
    operation_id="get_notification_stats",
)
async def get_notification_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> NotificationStatsResponse:
    service = NotificationService(db)
    total, unread, read, today = await service.get_stats(current_user.id)
    return NotificationStatsResponse(
        total=total,
        unread=unread,
        read=read,
        today=today,
    )


@router.patch(
    "/read-all",
    response_model=List[NotificationResponse],
    status_code=status.HTTP_200_OK,
    summary="Mark all notifications as read",
    description="Marks all unread notifications as read for the authenticated user.",
    operation_id="mark_all_notifications_read",
)
async def mark_all_read(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> List[NotificationResponse]:
    service = NotificationService(db)
    await service.mark_all_read(current_user.id)
    items = await service.get_user_notifications(user_id=current_user.id)
    return [NotificationResponse.from_orm_model(n) for n in items]


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Toggle notification read state",
    description="Updates read status for a specific notification belonging to authenticated user.",
    operation_id="toggle_notification_read",
)
async def toggle_notification_read(
    notification_id: UUID,
    payload: NotificationToggleReadRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> NotificationResponse:
    service = NotificationService(db)
    notif = await service.toggle_read(
        notification_id=notification_id,
        user_id=current_user.id,
        is_read=payload.read,
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    return NotificationResponse.from_orm_model(notif)


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a notification",
    description="Soft-deletes a notification belonging to authenticated user.",
    operation_id="delete_notification",
)
async def delete_notification(
    notification_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    service = NotificationService(db)
    deleted = await service.delete_notification(notification_id, current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True, "message": "Notification deleted"}


@router.delete(
    "",
    status_code=status.HTTP_200_OK,
    summary="Clear all notifications",
    description="Clears all notifications for the authenticated user.",
    operation_id="clear_all_notifications",
)
async def clear_all_notifications(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    service = NotificationService(db)
    await service.clear_all(current_user.id)
    return {"success": True, "message": "All notifications cleared"}

