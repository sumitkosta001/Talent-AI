"""Notification Database Repository.

Provides data access routines for user notifications using SQLAlchemy 2.0 Async ORM.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, desc, func, select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification

logger = logging.getLogger("talentai.repositories.notification")


class NotificationRepository:
    """Repository managing Notification entity database operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, notification: Notification) -> Notification:
        """Persist a new notification entity."""
        self.db.add(notification)
        if hasattr(self.db, "flush"):
            await self.db.flush()
        return notification

    async def get_by_id(self, notification_id: UUID | str) -> Optional[Notification]:
        """Fetch notification by ID."""
        if isinstance(notification_id, str):
            notification_id = UUID(notification_id)
        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.is_deleted == False,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: UUID | str,
        limit: int = 50,
        offset: int = 0,
        category: Optional[str] = None,
        is_read: Optional[bool] = None,
    ) -> List[Notification]:
        """Fetch notifications for a user, sorted newest first."""
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        conditions = [
            Notification.user_id == user_id,
            Notification.is_deleted == False,
        ]
        if category and category != "All":
            conditions.append(Notification.category == category)
        if is_read is not None:
            conditions.append(Notification.is_read == is_read)

        stmt = (
            select(Notification)
            .where(and_(*conditions))
            .order_by(desc(Notification.created_at))
            .limit(limit)
            .offset(offset)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_stats_by_user(self, user_id: UUID | str) -> Tuple[int, int, int, int]:
        """Return (total, unread, read, today) counts for a user."""
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        now = datetime.now(timezone.utc)
        start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

        base_filter = and_(
            Notification.user_id == user_id,
            Notification.is_deleted == False,
        )

        # Total
        total_stmt = select(func.count()).select_from(Notification).where(base_filter)
        total = (await self.db.execute(total_stmt)).scalar_one() or 0

        # Unread
        unread_stmt = select(func.count()).select_from(Notification).where(
            and_(base_filter, Notification.is_read == False)
        )
        unread = (await self.db.execute(unread_stmt)).scalar_one() or 0

        # Read
        read = total - unread

        # Today
        today_stmt = select(func.count()).select_from(Notification).where(
            and_(base_filter, Notification.created_at >= start_of_today)
        )
        today = (await self.db.execute(today_stmt)).scalar_one() or 0

        return total, unread, read, today

    async def mark_read(
        self, notification_id: UUID | str, user_id: UUID | str, is_read: bool = True
    ) -> Optional[Notification]:
        """Toggle read state for a notification belonging to user."""
        if isinstance(notification_id, str):
            notification_id = UUID(notification_id)
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
            Notification.is_deleted == False,
        )
        res = await self.db.execute(stmt)
        notif = res.scalar_one_or_none()
        if notif:
            notif.is_read = is_read
            await self.db.commit()
            await self.db.refresh(notif)
        return notif

    async def mark_all_read(self, user_id: UUID | str) -> int:
        """Mark all unread notifications as read for a user."""
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        stmt = (
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read == False,
                Notification.is_deleted == False,
            )
            .values(is_read=True)
        )
        res = await self.db.execute(stmt)
        await self.db.commit()
        return res.rowcount

    async def delete_notification(self, notification_id: UUID | str, user_id: UUID | str) -> bool:
        """Soft delete a notification belonging to user."""
        if isinstance(notification_id, str):
            notification_id = UUID(notification_id)
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
            Notification.is_deleted == False,
        )
        res = await self.db.execute(stmt)
        notif = res.scalar_one_or_none()
        if notif:
            notif.is_deleted = True
            notif.deleted_at = datetime.now(timezone.utc)
            await self.db.commit()
            return True
        return False

    async def clear_all(self, user_id: UUID | str) -> int:
        """Soft delete all notifications for a user."""
        if isinstance(user_id, str):
            user_id = UUID(user_id)

        now = datetime.now(timezone.utc)
        stmt = (
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_deleted == False,
            )
            .values(is_deleted=True, deleted_at=now)
        )
        res = await self.db.execute(stmt)
        await self.db.commit()
        return res.rowcount

