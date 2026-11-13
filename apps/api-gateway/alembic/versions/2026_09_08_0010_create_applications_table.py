"""Create applications table for candidate job applications.

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-09-08 00:10:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create PostgreSQL native enum type for application status
    application_status_enum = postgresql.ENUM(
        "applied",
        "reviewed",
        "interviewed",
        "rejected",
        "accepted",
        name="application_status",
        create_type=False,
    )
    application_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "applications",
        # Primary key — UUID v4
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Foreign keys
        sa.Column(
            "candidate_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "resume_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("candidate_resumes.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        # Status enum column
        sa.Column(
            "status",
            postgresql.ENUM(
                "applied",
                "reviewed",
                "interviewed",
                "rejected",
                "accepted",
                name="application_status",
                create_type=False,
            ),
            nullable=False,
            server_default=sa.text("'applied'"),
            index=True,
        ),
        # Content
        sa.Column("cover_letter", sa.Text, nullable=True),
        # Timestamps
        sa.Column(
            "applied_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "withdrawn_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        # BaseModel mixin columns (TimestampMixin, SoftDeleteMixin, AuditMixin)
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("is_deleted", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        # Unique constraint: one application per candidate per job
        sa.UniqueConstraint("candidate_id", "job_id", name="uq_applications_candidate_id_job_id"),
    )

    # Composite index for listing a candidate's applications by date
    op.create_index(
        "ix_applications_candidate_applied_at",
        "applications",
        ["candidate_id", "applied_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_applications_candidate_applied_at", table_name="applications")
    op.drop_table("applications")
    op.execute("DROP TYPE IF EXISTS application_status")
