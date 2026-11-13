"""Add candidate offer response fields to applications table.

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-09-11 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create native PostgreSQL enum type if it does not already exist
    candidate_offer_response_enum = postgresql.ENUM(
        "accepted",
        "declined",
        name="candidate_offer_response",
        create_type=False,
    )
    op.execute(
        sa.text(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'candidate_offer_response') THEN
                    CREATE TYPE candidate_offer_response AS ENUM ('accepted', 'declined');
                END IF;
            END
            $$;
            """
        )
    )

    # 2. Add columns to applications table
    op.add_column(
        "applications",
        sa.Column(
            "candidate_offer_response",
            candidate_offer_response_enum,
            nullable=True,
        ),
    )
    op.add_column(
        "applications",
        sa.Column(
            "offer_response_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "applications",
        sa.Column(
            "offer_response_note",
            sa.Text(),
            nullable=True,
        ),
    )

    # 3. Create index on candidate_offer_response
    op.create_index(
        "ix_applications_candidate_offer_response",
        "applications",
        ["candidate_offer_response"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_applications_candidate_offer_response", table_name="applications")
    op.drop_column("applications", "offer_response_note")
    op.drop_column("applications", "offer_response_at")
    op.drop_column("applications", "candidate_offer_response")

    op.execute(
        sa.text(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'candidate_offer_response') THEN
                    DROP TYPE candidate_offer_response;
                END IF;
            END
            $$;
            """
        )
    )

