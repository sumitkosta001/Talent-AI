"""Notification SQLAlchemy 2.0 ORM Entity Model.

Represents an in-app notification delivered to a user (e.g., candidate).
Stores status updates, job alerts, system notices, and read receipts.

Table: notifications
Primary Key: id (UUID v4, inherited from BaseModel)
Indexes: user_id, is_read, created_at, category
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Any, Dict, TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


class Notification(BaseModel):
    """User in-app notification entity.

    Attributes:
        user_id: FK referencing users.id (the recipient of the notification).
        type: Descriptive notification type string (e.g. 'Application Status Updates').
        category: Broad category (e.g. 'Applications', 'Jobs', 'Interviews').
        priority: Priority level ('High', 'Medium', 'Low').
        title: Notification header/title.
        description: Informative message body.
        is_read: Read receipt boolean flag.
        related_id: Optional ID of referenced entity (e.g. application_id, job_id).
        related_route: Optional frontend route for navigation.
        extra_data: Optional arbitrary JSON metadata dictionary.
    """

    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Recipient user ID.",
    )

    type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="Application Status Updates",
        doc="Notification type name.",
    )

    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Applications",
        index=True,
        doc="Category name (e.g. Applications, Jobs, System).",
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Medium",
        doc="Priority level ('High', 'Medium', 'Low').",
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Notification title.",
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Notification message content.",
    )

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
        index=True,
        doc="Whether notification was read by user.",
    )

    related_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        doc="Referenced entity ID.",
    )

    related_route: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        doc="Frontend route to navigate to.",
    )

    extra_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        default=None,
        doc="Arbitrary structured metadata.",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read"),
        Index("ix_notifications_user_created", "user_id", "created_at"),
    )

