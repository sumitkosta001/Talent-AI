"""Application Status History SQLAlchemy 2.0 ORM Entity Model.

Represents an immutable audit trail entry recording each lifecycle status transition
for candidate job applications.

Tracks:
- Application referenced (FK applications.id)
- Previous status (nullable only for initial application submission)
- New status (required)
- Actor who initiated the status change (FK users.id, nullable for system actions)
- Timestamp when the status change occurred (changed_at)
- Optional free-text note / comment explaining the transition reason
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDMixin
from app.models.enums import ApplicationStatus

if TYPE_CHECKING:
    from app.models.application import Application
    from app.models.user import User


class ApplicationStatusHistory(Base, UUIDMixin):
    """Application lifecycle status change audit log record.

    Attributes:
        id: Primary key UUID v4 (from UUIDMixin).
        application_id: FK referencing applications.id.
        previous_status: ApplicationStatus before the transition (None on initial creation).
        new_status: ApplicationStatus after the transition.
        actor_id: FK referencing users.id (the user who made the transition).
        changed_at: UTC timestamp when the status transition was committed.
        note: Optional contextual note or reason for the status transition.
    """

    __tablename__ = "application_status_history"

    # ======================================================================
    # FOREIGN KEYS
    # ======================================================================

    application_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Foreign key referencing applications.id.",
    )

    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
        index=True,
        doc="Foreign key referencing users.id for the user who executed the transition.",
    )

    # ======================================================================
    # STATUS TRACKING
    # ======================================================================

    previous_status: Mapped[Optional[ApplicationStatus]] = mapped_column(
        PG_ENUM(
            ApplicationStatus,
            name="application_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda e: [member.value for member in e],
        ),
        nullable=True,
        default=None,
        doc="Application status prior to this transition event (null for initial creation).",
    )

    new_status: Mapped[ApplicationStatus] = mapped_column(
        PG_ENUM(
            ApplicationStatus,
            name="application_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda e: [member.value for member in e],
        ),
        nullable=False,
        index=True,
        doc="Target application status resulting from this transition event.",
    )

    # ======================================================================
    # TIMESTAMPS & NOTES
    # ======================================================================

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
        index=True,
        doc="UTC timestamp when the transition was executed.",
    )

    note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default=None,
        doc="Optional note or reason provided for this status change.",
    )

    # ======================================================================
    # RELATIONSHIPS
    # ======================================================================

    application: Mapped["Application"] = relationship(
        "Application",
        foreign_keys=[application_id],
        back_populates="status_history",
        uselist=False,
        doc="The application associated with this status transition record.",
    )

    actor: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[actor_id],
        uselist=False,
        doc="The user who performed the status transition.",
    )

    # ======================================================================
    # TABLE ARGS & INDEXES
    # ======================================================================

    __table_args__ = (
        Index(
            "ix_app_status_history_app_changed_at",
            "application_id",
            "changed_at",
        ),
        {
            "comment": (
                "Immutable audit log recording every lifecycle status transition "
                "for candidate job applications."
            ),
        },
    )

    def __repr__(self) -> str:
        """Return a string representation of the history item."""
        prev = self.previous_status.value if self.previous_status else "None"
        new_val = self.new_status.value if hasattr(self.new_status, "value") else str(self.new_status)
        return (
            f"<ApplicationStatusHistory("
            f"id={self.id!r}, "
            f"application_id={self.application_id!r}, "
            f"{prev} -> {new_val}"
            f")>"
        )
