"""Application Status Transition Service.

Centralized domain service managing lifecycle status transitions for candidate job applications.

Enforces:
1. Valid transition paths per the defined state machine map.
2. Terminal state immutability (HIRED, REJECTED, WITHDRAWN cannot transition).
3. Non-idempotent transition policy (same-status requests are rejected).
4. Strict RBAC actor permissions:
   - Candidates can only transition their own applications to WITHDRAWN (when eligible).
   - Authorized Recruiters (or admins) can advance/reject applications for jobs belonging to their company.
   - Candidates cannot trigger recruiter transitions (SCREENING, SHORTLISTED, INTERVIEW, OFFER, HIRED).
   - Recruiters cannot withdraw on behalf of candidates.
   - Cross-company recruiter actions are forbidden.
5. Consistent timestamp management:
   - `updated_at` updated on every transition.
   - `withdrawn_at` set when transitioning to WITHDRAWN and preserved permanently.
6. Transactional persistence with row locking (`with_for_update`) to prevent race conditions / lost updates.
"""

import logging
from uuid import UUID
from datetime import datetime, timezone
from typing import Dict, Set, Union, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.application import Application
from app.models.job import Job
from app.models.user import User
from app.models.enums import ApplicationStatus, UserRole
from app.exceptions.application import (
    ApplicationNotFoundError,
    InvalidStatusTransitionError,
    WithdrawNotAllowedError,
)
from app.exceptions.auth import PermissionDeniedError
from app.repositories.application_repository import ApplicationRepository

logger = logging.getLogger("talentai.services.application_status_transition")

# ---------------------------------------------------------------------------
# State Machine Transition Graph
# ---------------------------------------------------------------------------
# Terminal states: HIRED, REJECTED, WITHDRAWN (no outgoing transitions)
# Canonical transitions:
#   APPLIED     -> {SCREENING, REJECTED, WITHDRAWN}
#   SCREENING   -> {SHORTLISTED, REJECTED, WITHDRAWN}
#   SHORTLISTED -> {INTERVIEW, REJECTED, WITHDRAWN}
#   INTERVIEW   -> {OFFER, REJECTED, WITHDRAWN}
#   OFFER       -> {HIRED, REJECTED, WITHDRAWN}
#
# Also support legacy compatibility states:
#   REVIEWED    -> {SHORTLISTED, INTERVIEW, REJECTED, WITHDRAWN}
#   INTERVIEWED -> {OFFER, REJECTED, WITHDRAWN}
#   ACCEPTED    -> Terminal
# ---------------------------------------------------------------------------

TRANSITION_GRAPH: Dict[ApplicationStatus, Set[ApplicationStatus]] = {
    ApplicationStatus.APPLIED: {
        ApplicationStatus.SCREENING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
        # Allow legacy alias target if requested
        ApplicationStatus.REVIEWED,
    },
    ApplicationStatus.SCREENING: {
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.SHORTLISTED: {
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.INTERVIEWED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.INTERVIEW: {
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.OFFER: {
        ApplicationStatus.HIRED,
        ApplicationStatus.ACCEPTED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    # Terminal states
    ApplicationStatus.HIRED: set(),
    ApplicationStatus.REJECTED: set(),
    ApplicationStatus.WITHDRAWN: set(),
    # Legacy aliases
    ApplicationStatus.REVIEWED: {
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.INTERVIEWED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.INTERVIEWED: {
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    },
    ApplicationStatus.ACCEPTED: set(),
}

TERMINAL_STATUSES: Set[ApplicationStatus] = {
    ApplicationStatus.HIRED,
    ApplicationStatus.REJECTED,
    ApplicationStatus.WITHDRAWN,
    ApplicationStatus.ACCEPTED,
}

RECRUITER_ADVANCE_STATUSES: Set[ApplicationStatus] = {
    ApplicationStatus.SCREENING,
    ApplicationStatus.SHORTLISTED,
    ApplicationStatus.INTERVIEW,
    ApplicationStatus.OFFER,
    ApplicationStatus.HIRED,
    ApplicationStatus.REJECTED,
    # Legacy aliases
    ApplicationStatus.REVIEWED,
    ApplicationStatus.INTERVIEWED,
    ApplicationStatus.ACCEPTED,
}


class ApplicationStatusTransitionService:
    """Centralized service for coordinating and validating application status changes."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize service with database session."""
        self.db = db
        self.repository = ApplicationRepository(db)

    def validate_transition(
        self,
        current_status: ApplicationStatus,
        target_status: ApplicationStatus,
    ) -> None:
        """Verify that transitioning from current_status to target_status is valid.
        
        Raises:
            InvalidStatusTransitionError: If same status, terminal state, or transition not allowed.
        """
        curr_val = current_status.value if hasattr(current_status, "value") else str(current_status)
        target_val = target_status.value if hasattr(target_status, "value") else str(target_status)

        # 1. Reject same-status requests (no-op / non-idempotent)
        if current_status == target_status or curr_val.lower() == target_val.lower():
            raise InvalidStatusTransitionError(
                current_status=curr_val,
                target_status=target_val,
                message=f"Application is already in '{curr_val}' status.",
            )

        # 2. Check if current status is terminal
        if current_status in TERMINAL_STATUSES:
            raise InvalidStatusTransitionError(
                current_status=curr_val,
                target_status=target_val,
                message=f"Cannot transition application from terminal status '{curr_val}'.",
            )

        # 3. Check allowed transitions from graph
        allowed = TRANSITION_GRAPH.get(current_status, set())
        if target_status not in allowed:
            raise InvalidStatusTransitionError(
                current_status=curr_val,
                target_status=target_val,
                message=f"Transition from '{curr_val}' to '{target_val}' is not permitted.",
            )

    async def validate_actor_permissions(
        self,
        application: Application,
        actor: User,
        target_status: ApplicationStatus,
    ) -> None:
        """Enforce strict actor authorization and ownership boundaries.
        
        Rules:
        - CANDIDATE:
          - Can only transition to WITHDRAWN.
          - Can only withdraw their own application.
          - Cannot transition to any recruiter-controlled status.
        - RECRUITER / HIRING_MANAGER:
          - Cannot transition to WITHDRAWN.
          - Can only transition applications for jobs posted by their own company.
          - Must have an associated company.
        - SUPER_ADMIN:
          - Can perform recruiter transitions across companies, but cannot withdraw on candidate's behalf.
        """
        actor_role = actor.role.value if hasattr(actor.role, "value") else str(actor.role)
        is_candidate = actor.role == UserRole.CANDIDATE or actor_role == "candidate"
        is_recruiter_role = (
            actor.role in (UserRole.RECRUITER, UserRole.HIRING_MANAGER)
            or actor_role in ("recruiter", "hiring_manager", "company")
        )

        # Candidate permissions
        if is_candidate:
            if target_status != ApplicationStatus.WITHDRAWN:
                raise PermissionDeniedError(
                    "Candidates are only authorized to withdraw their applications, not advance status."
                )
            if application.candidate_id != actor.id:
                # Return 404 to avoid IDOR information disclosure
                raise ApplicationNotFoundError(application.id)
            return

        # Superuser bypass for recruiter actions
        if actor.is_superuser:
            if target_status == ApplicationStatus.WITHDRAWN:
                raise PermissionDeniedError(
                    "Recruiters and administrators cannot withdraw applications on behalf of candidates."
                )
            return

        # Recruiter permissions
        if is_recruiter_role:
            if target_status == ApplicationStatus.WITHDRAWN:
                raise PermissionDeniedError(
                    "Recruiters cannot withdraw applications on behalf of candidates."
                )

            if not actor.company_id:
                raise PermissionDeniedError(
                    "Recruiter account is not affiliated with any company."
                )

            # Verify that the application belongs to a job from the recruiter's company
            job_stmt = select(Job).where(Job.id == application.job_id, Job.is_deleted == False)
            job_res = await self.db.execute(job_stmt)
            job = job_res.scalar_one_or_none()

            if not job or job.company_id != actor.company_id:
                # Return 403 Forbidden for cross-company recruiter access
                raise PermissionDeniedError(
                    "Access denied. You can only update applications for jobs belonging to your company."
                )
            return

        # Any other unhandled role
        raise PermissionDeniedError("Unauthorized role for application status transitions.")

    async def transition_status(
        self,
        application_id: Union[UUID, str],
        target_status: Union[ApplicationStatus, str],
        actor: User,
        note: Optional[str] = None,
    ) -> Application:
        """Execute a secure, transactional status transition for an application with audit logging.
        
        Args:
            application_id: UUID or string ID of target application.
            target_status: Target ApplicationStatus enum member or valid status string.
            actor: Authenticated User performing the transition.
            note: Optional note or comment explaining the reason for the transition.
            
        Returns:
            Updated and persisted Application entity.
            
        Raises:
            ApplicationNotFoundError: If application does not exist, is deleted, or not owned (for candidate).
            InvalidStatusTransitionError: If transition is disallowed by state machine (409).
            WithdrawNotAllowedError: If candidate withdrawal is attempted from disallowed status (409).
            PermissionDeniedError: If actor lacks permission or acts across companies (403).
        """
        from app.models.application_status_history import ApplicationStatusHistory

        if isinstance(application_id, str):
            application_id = UUID(application_id)

        # Normalize target_status
        if isinstance(target_status, str):
            status_val = target_status.strip().lower()
            if status_val in ApplicationStatus._value2member_map_:
                target_status = ApplicationStatus(status_val)
            else:
                raise InvalidStatusTransitionError(
                    current_status="unknown",
                    target_status=target_status,
                    message=f"Invalid application status '{target_status}'.",
                )

        # 1. Fetch application with row-level lock (FOR UPDATE) to prevent race conditions
        application = await self.repository.get_by_id(application_id, for_update=True)
        if not application or application.is_deleted:
            raise ApplicationNotFoundError(application_id)

        # 2. Validate actor permissions (ownership, company isolation, role restrictions)
        await self.validate_actor_permissions(application, actor, target_status)

        # 3. Validate state machine transition rules
        self.validate_transition(application.status, target_status)

        # 4. Capture previous status
        previous_status = application.status

        # 5. Apply transition mutations
        now = datetime.now(timezone.utc)
        application.status = target_status
        application.updated_at = now
        application.updated_by = actor.id

        if target_status == ApplicationStatus.WITHDRAWN:
            application.withdrawn_at = now

        # 6. Create immutable audit history record
        history_item = ApplicationStatusHistory(
            application_id=application.id,
            actor_id=actor.id,
            previous_status=previous_status,
            new_status=target_status,
            changed_at=now,
            note=note.strip() if note and note.strip() else None,
        )

        # 7. Persist both application update and history record atomically in one transaction
        saved_app, _ = await self.repository.save_with_history(application, history_item)
        logger.info(
            "Application %s transitioned from %s to %s by user %s (audit history logged)",
            application.id,
            previous_status,
            target_status,
            actor.id,
        )

        # 8. Notify candidate if status was updated by a recruiter / admin (not candidate self-withdrawal)
        actor_role = actor.role.value if hasattr(actor.role, "value") else str(actor.role)
        is_candidate = actor.role == UserRole.CANDIDATE or actor_role == "candidate"
        if not is_candidate:
            try:
                # Fetch job details to include job title & company
                job_stmt = select(Job).where(Job.id == application.job_id)
                job_res = await self.db.execute(job_stmt)
                job = job_res.scalar_one_or_none()
                job_title = job.title if job else "Position"

                from app.services.notification_service import NotificationService
                notif_service = NotificationService(self.db)
                await notif_service.notify_candidate_status_update(
                    candidate_id=application.candidate_id,
                    application_id=application.id,
                    job_title=job_title,
                    new_status=target_status.value if hasattr(target_status, "value") else str(target_status),
                )
                await self.db.commit()
            except Exception as e:
                logger.warning("Failed to generate in-app notification for status update: %s", e)

        return saved_app

    async def get_application_history(
        self,
        application_id: Union[UUID, str],
        actor: User,
    ) -> List["ApplicationStatusHistory"]:
        """Retrieve chronological status transition history for an application with authorization.

        Candidates may only view history for their own applications.
        Recruiters may view history for applications belonging to jobs from their company.
        """
        from app.models.application_status_history import ApplicationStatusHistory

        if isinstance(application_id, str):
            application_id = UUID(application_id)

        application = await self.repository.get_by_id(application_id)
        if not application or application.is_deleted:
            raise ApplicationNotFoundError(application_id)

        actor_role = actor.role.value if hasattr(actor.role, "value") else str(actor.role)
        is_candidate = actor.role == UserRole.CANDIDATE or actor_role == "candidate"

        if is_candidate:
            if application.candidate_id != actor.id:
                raise ApplicationNotFoundError(application.id)
        elif not actor.is_superuser:
            if not actor.company_id:
                raise PermissionDeniedError("Recruiter account is not affiliated with any company.")

            job_stmt = select(Job).where(Job.id == application.job_id, Job.is_deleted == False)
            job_res = await self.db.execute(job_stmt)
            job = job_res.scalar_one_or_none()

            if not job or job.company_id != actor.company_id:
                raise PermissionDeniedError("Access denied. You can only view applications for your company.")

        return await self.repository.get_history(application_id)

