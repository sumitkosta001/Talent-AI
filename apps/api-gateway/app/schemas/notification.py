"""Notification Pydantic Schemas.

Defines request and response schemas for user notifications.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NotificationResponse(BaseModel):
    """Schema for returning a notification to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    type: str
    category: str
    priority: str
    title: str
    description: str
    timestamp: str
    read: bool
    archived: bool = False
    relatedId: Optional[str] = None
    relatedRoute: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    @classmethod
    def from_orm_model(cls, n: Any) -> "NotificationResponse":
        return cls(
            id=str(n.id),
            type=n.type,
            category=n.category,
            priority=n.priority,
            title=n.title,
            description=n.description,
            timestamp=n.created_at.isoformat() if n.created_at else datetime.utcnow().isoformat(),
            read=n.is_read,
            archived=False,
            relatedId=n.related_id,
            relatedRoute=n.related_route,
            metadata=n.extra_data,
        )


class NotificationStatsResponse(BaseModel):
    """Notification statistical overview for dashboard tabs/badges."""

    total: int = 0
    unread: int = 0
    read: int = 0
    today: int = 0


class NotificationToggleReadRequest(BaseModel):
    """Request payload to toggle notification read status."""

    read: bool = Field(..., description="Desired read state")

