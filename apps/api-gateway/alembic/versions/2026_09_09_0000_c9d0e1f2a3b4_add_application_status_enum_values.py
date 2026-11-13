"""Add new application_status enum values (screening, shortlisted, interview, offer, hired, withdrawn).

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-09-09 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c9d0e1f2a3b4"
down_revision: Union[str, None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# New enum values to add to the existing PostgreSQL 'application_status' enum
NEW_STATUSES = [
    "screening",
    "shortlisted",
    "interview",
    "offer",
    "hired",
    "withdrawn",
]


def upgrade() -> None:
    """Add new enum labels to application_status PostgreSQL native enum type.
    
    Using ALTER TYPE ... ADD VALUE IF NOT EXISTS.
    In PostgreSQL, adding enum values cannot run inside an outer multi-statement
    transaction block in certain versions, so we execute with autocommit if needed.
    """
    bind = op.get_bind()
    for val in NEW_STATUSES:
        # Check if value already exists to make it idempotent
        bind.execute(
            sa.text(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM pg_enum
                        JOIN pg_type ON pg_enum.enumtypid = pg_type.oid
                        WHERE pg_type.typname = 'application_status'
                        AND pg_enum.enumlabel = '{val}'
                    ) THEN
                        ALTER TYPE application_status ADD VALUE '{val}';
                    END IF;
                END
                $$;
                """
            )
        )


def downgrade() -> None:
    """Downgrade enum values if needed.
    
    In PostgreSQL, removing enum values directly is not supported via ALTER TYPE DROP VALUE.
    To safely downgrade without breaking existing rows or constraints:
    Any row with a new status would need to be migrated back to legacy equivalents before type recreation.
    Since enum removal in production postgres is high risk, we leave the values in place or re-create
    the type if completely empty. Here we document the downgrade safety strategy.
    """
    # Safe downgrade: Remap any new statuses back to legacy equivalents if present
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE applications SET status = 'applied' WHERE status::text IN ('screening', 'shortlisted');
            UPDATE applications SET status = 'interviewed' WHERE status::text = 'interview';
            UPDATE applications SET status = 'accepted' WHERE status::text IN ('offer', 'hired');
            UPDATE applications SET status = 'rejected' WHERE status::text = 'withdrawn';
            """
        )
    )
