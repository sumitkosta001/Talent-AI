"""Application SQLAlchemy 2.0 ORM Entity Model.

Represents a candidate's application to a specific job posting.
Each application tracks the candidate, the job applied for, an optional
resume attachment, cover letter, application status, and timestamps.

Ownership chain:
    User (candidate) → Application → Job
    Application → Resume (optional attachment)

Table: applications
Primary Key: id (UUID v4, inherited from BaseModel)
Unique Constraint: (candidate_id, job_id) — prevents duplicate applications.
Indexes: candidate_id, job_id, resume_id, status, applied_at
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import BaseModel
from app.models.enums import ApplicationStatus, CandidateOfferResponse

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.resume import Resume
    from app.models.user import User
    from app.models.application_status_history import ApplicationStatusHistory


class Application(BaseModel):
    """Candidate job application entity.

    Tracks a candidate's application to a job posting, including the optional
    resume used, cover letter text, lifecycle status, and relevant timestamps.

    Attributes:
        candidate_id:   FK to users.id — the candidate who applied.
        job_id:         FK to jobs.id — the job being applied to.
        resume_id:      FK to candidate_resumes.id — optional resume attachment.
        status:         Application lifecycle status (defaults to APPLIED).
        cover_letter:   Free-text cover letter provided by the candidate.
        applied_at:     UTC timestamp when the application was submitted.
        withdrawn_at:   UTC timestamp when the candidate withdrew (nullable).

    Inherited from BaseModel:
        id, created_at, updated_at, is_deleted, deleted_at, created_by, updated_by
    """

    __tablename__ = "applications"

    # ======================================================================
    # FOREIGN KEYS
    # ======================================================================

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Foreign key referencing users.id (candidate who submitted this application).",
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Foreign key referencing jobs.id (job being applied to).",
    )

    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("candidate_resumes.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
        index=True,
        doc="Foreign key referencing candidate_resumes.id (resume used for this application).",
    )

    # ======================================================================
    # STATUS
    # ======================================================================

    status: Mapped[ApplicationStatus] = mapped_column(
        PG_ENUM(
            ApplicationStatus,
            name="application_status",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda e: [member.value for member in e],
        ),
        nullable=False,
        default=ApplicationStatus.APPLIED,
        server_default=text("'applied'"),
        index=True,
        doc="Application lifecycle status (applied, reviewed, interviewed, rejected, accepted).",
    )

    # ======================================================================
    # CONTENT
    # ======================================================================

    cover_letter: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default=None,
        doc="Free-text cover letter provided by the candidate.",
    )

    # ======================================================================
    # TIMESTAMPS
    # ======================================================================

    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
        doc="UTC timestamp when the application was submitted.",
    )

    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        doc="UTC timestamp when the candidate withdrew the application.",
    )

    # ======================================================================
    # CANDIDATE OFFER RESPONSE
    # ======================================================================

    candidate_offer_response: Mapped[Optional[CandidateOfferResponse]] = mapped_column(
        PG_ENUM(
            CandidateOfferResponse,
            name="candidate_offer_response",
            create_constraint=False,
            native_enum=True,
            values_callable=lambda e: [member.value for member in e],
        ),
        nullable=True,
        default=None,
        index=True,
        doc="Candidate response to extended job offer (accepted, declined).",
    )

    offer_response_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        doc="UTC timestamp when the candidate responded to the job offer.",
    )

    offer_response_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default=None,
        doc="Optional note/message provided by the candidate when responding to the offer.",
    )

    # ======================================================================
    # RELATIONSHIPS
    # ======================================================================

    candidate: Mapped["User"] = relationship(
        "User",
        foreign_keys=[candidate_id],
        uselist=False,
        doc="The candidate user who submitted this application.",
    )

    job: Mapped["Job"] = relationship(
        "Job",
        foreign_keys=[job_id],
        uselist=False,
        doc="The job posting this application is for.",
    )

    resume: Mapped[Optional["Resume"]] = relationship(
        "Resume",
        foreign_keys=[resume_id],
        uselist=False,
        doc="The resume document attached to this application.",
    )

    status_history: Mapped[list["ApplicationStatusHistory"]] = relationship(
        "ApplicationStatusHistory",
        back_populates="application",
        order_by="ApplicationStatusHistory.changed_at.asc()",
        cascade="all, delete-orphan",
        doc="Chronological status transition audit log records for this application.",
    )

    # ======================================================================
    # TABLE-LEVEL CONSTRAINTS AND INDEXES
    # ======================================================================


    __table_args__ = (
        # Prevent duplicate applications: one candidate per job.
        UniqueConstraint(
            "candidate_id",
            "job_id",
            name="uq_applications_candidate_id_job_id",
        ),

        # Composite index for listing a candidate's applications by date.
        Index(
            "ix_applications_candidate_applied_at",
            "candidate_id",
            "applied_at",
        ),

        # Table comment visible in PostgreSQL catalog.
        {
            "comment": (
                "Candidate job applications linking users to jobs with status tracking, "
                "optional resume attachment, and cover letter."
            ),
        },
    )

    # ======================================================================
    # REPRESENTATION
    # ======================================================================

    def __repr__(self) -> str:
        """Return a developer-friendly string representation."""
        return (
            f"<Application("
            f"id={self.id!r}, "
            f"candidate_id={self.candidate_id!r}, "
            f"job_id={self.job_id!r}, "
            f"status={self.status.value!r}"
            f")>"
        )
