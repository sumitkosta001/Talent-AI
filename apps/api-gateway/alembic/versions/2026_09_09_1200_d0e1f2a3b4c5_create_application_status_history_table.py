"""Create application_status_history table for status transition audit logging.

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-09-09 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d0e1f2a3b4c5"
down_revision: Union[str, None] = "c9d0e1f2a3b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # application_status enum is already created and updated in previous migrations.
    # We reference it with create_type=False.
    status_enum = postgresql.ENUM(
        "applied",
        "reviewed",
        "interviewed",
        "rejected",
        "accepted",
        "screening",
        "shortlisted",
        "interview",
        "offer",
        "hired",
        "withdrawn",
        name="application_status",
        create_type=False,
    )

    op.create_table(
        "application_status_history",
        # Primary key — UUID v4
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Foreign key referencing applications.id
        sa.Column(
            "application_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("applications.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        # Foreign key referencing users.id (actor)
        sa.Column(
            "actor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        # Previous status (nullable for initial creation)
        sa.Column(
            "previous_status",
            status_enum,
            nullable=True,
        ),
        # New status (required)
        sa.Column(
            "new_status",
            status_enum,
            nullable=False,
            index=True,
        ),
        # Timestamp
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        # Optional note/reason
        sa.Column(
            "note",
            sa.Text,
            nullable=True,
        ),
        comment="Immutable audit log recording every lifecycle status transition for candidate job applications.",
    )

    # Composite index for querying history chronologically per application
    op.create_index(
        "ix_app_status_history_app_changed_at",
        "application_status_history",
        ["application_id", "changed_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_app_status_history_app_changed_at", table_name="application_status_history")
    op.drop_table("application_status_history")
