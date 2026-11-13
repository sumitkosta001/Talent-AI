"""Application Management Service Layer.

Encapsulates candidate application submission, validation coordination, and repository persistence.
"""

from uuid import UUID
from datetime import datetime, timezone
from math import ceil
from typing import Optional, Union, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.user import User
from app.models.enums import ApplicationStatus
from app.schemas.application import ApplicationCreate, ApplicationPaginatedResponse, ApplicationResponse
from app.services.application_validator import ApplicationValidator
from app.repositories.application_repository import ApplicationRepository
from app.exceptions.application import ApplicationNotFoundError, WithdrawNotAllowedError

# Statuses from which a candidate is allowed to self-withdraw.
_WITHDRAWABLE_STATUSES = {ApplicationStatus.APPLIED, ApplicationStatus.REVIEWED}


class ApplicationService:
    """Service class handling candidate application operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize ApplicationService with AsyncSession, validator, and repository."""
        self.db = db
        self.validator = ApplicationValidator(db)
        self.repository = ApplicationRepository(db)

    async def apply_to_job(
        self,
        job_id: Union[UUID, str],
        data: ApplicationCreate,
        candidate_user: User,
    ) -> Application:
        """Apply for a published job on behalf of the authenticated candidate.
        
        Processing steps:
        1. Validate candidate eligibility, job publication eligibility, resume ownership, and duplicate check.
        2. Create the Application entity with candidate_id from authenticated user and path job_id.
        3. Persist and commit via ApplicationRepository (handling race conditions and DB unique constraint).
        
        Args:
            job_id: Path job UUID being applied to.
            data: Application creation payload (optional resume_id, cover_letter).
            candidate_user: Authenticated User entity with CANDIDATE role.
            
        Returns:
            Newly created and persisted Application entity.
        """
        if isinstance(job_id, str):
            job_id = UUID(job_id)

        # 1. Run all validations: candidate eligibility, job published, resume owned, not duplicate
        await self.validator.validate_application_submission(
            user=candidate_user,
            job_id=job_id,
            resume_id=data.resume_id,
        )

        now = datetime.now(timezone.utc)

        # 2. Instantiate Application entity
        application = Application(
            candidate_id=candidate_user.id,
            job_id=job_id,
            resume_id=data.resume_id,
            status=ApplicationStatus.APPLIED,
            cover_letter=data.cover_letter,
            applied_at=now,
            created_at=now,
            updated_at=now,
            created_by=candidate_user.id,
            updated_by=candidate_user.id,
        )

        # 3. Persist to DB with race-condition / unique constraint safety
        return await self.repository.create_application(application)

    # ---------------------------------------------------------------------------
    # STEP 4: Candidate read & withdraw operations
    # ---------------------------------------------------------------------------

    async def list_applications(
        self,
        candidate_user: User,
        page: int = 1,
        size: int = 10,
    ) -> ApplicationPaginatedResponse:
        """Return a paginated list of active applications belonging to the authenticated candidate.

        Applications are sorted newest-first by applied_at. The caller's identity is
        taken exclusively from the authenticated User entity; candidate_id is never
        accepted from query parameters.
        """
        offset = (page - 1) * size
        items, total = await self.repository.list_by_candidate(
            candidate_id=candidate_user.id,
            limit=size,
            offset=offset,
        )
        total_pages = ceil(total / size) if total > 0 else 0
        return ApplicationPaginatedResponse(
            items=[ApplicationResponse.model_validate(a) for a in items],
            total=total,
            page=page,
            size=size,
            total_pages=total_pages,
        )

    async def get_application_detail(
        self,
        application_id: Union[UUID, str],
        candidate_user: User,
    ) -> Application:
        """Fetch a single application owned by the authenticated candidate.

        Returns 404 for records that do not exist, are soft-deleted, or belong to
        another candidate. This uniform response prevents IDOR information leakage.
        """
        if isinstance(application_id, str):
            application_id = UUID(application_id)

        application = await self.repository.get_by_candidate_and_id(
            candidate_id=candidate_user.id,
            application_id=application_id,
        )
        if application is None:
            raise ApplicationNotFoundError(application_id)
        return application

    async def withdraw_application(
        self,
        application_id: Union[UUID, str],
        candidate_user: User,
    ) -> Application:
        """Withdraw an application owned by the authenticated candidate.

        Validation rules:
        - The application must exist, not be deleted, and be owned by the candidate.
        - The current status must be APPLIED or REVIEWED; any other status raises
          WithdrawNotAllowedError (409 Conflict).
        - withdrawn_at and updated_at are set to the current UTC timestamp.
        - updated_by is set to the candidate's user ID for audit purposes.

        Idempotency note: if the application is already withdrawn (withdrawn_at is
        set), it will still be APPLIED/REVIEWED in the status column (withdrawal is
        tracked via timestamp, not a dedicated status value), so the same call is
        safe to retry.
        """
        if isinstance(application_id, str):
            application_id = UUID(application_id)

        application = await self.repository.get_by_candidate_and_id(
            candidate_id=candidate_user.id,
            application_id=application_id,
        )
        if application is None:
            raise ApplicationNotFoundError(application_id)

        if application.status not in _WITHDRAWABLE_STATUSES:
            raise WithdrawNotAllowedError(
                status=application.status.value if hasattr(application.status, "value") else str(application.status)
            )

        now = datetime.now(timezone.utc)
        application.withdrawn_at = now
        application.updated_at = now
        application.updated_by = candidate_user.id

        return await self.repository.save(application)

