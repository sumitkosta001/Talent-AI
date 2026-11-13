"""Application Validation Service.

Encapsulates reusable database-backed validations for application operations:
1. Candidate eligibility check (authenticated user is CANDIDATE role, active, not deleted).
2. Job eligibility check (job exists, published, not closed, not deleted).
3. Resume ownership check (resume exists, not deleted, belongs to the candidate).
4. Duplicate application check (prevents re-applying to the same job).
"""

from uuid import UUID
from typing import Optional, Union
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.job import Job
from app.models.resume import Resume
from app.models.candidate_profile import CandidateProfile
from app.models.application import Application
from app.models.enums import UserRole, JobStatus
from app.exceptions.application import (
    IneligibleCandidateError,
    JobNotOpenForApplicationError,
    InvalidResumeAttachmentError,
    DuplicateApplicationError,
)
from app.exceptions.jobs import JobNotFoundError


class ApplicationValidator:
    """Service providing reusable business validation rules for job applications."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize with an active AsyncSession."""
        self.db = db

    def validate_candidate_eligibility(self, user: User) -> None:
        """Ensure the authenticated user is an eligible active candidate.
        
        Args:
            user: Authenticated User entity.
            
        Raises:
            IneligibleCandidateError: If user is not active, deleted, or role is not CANDIDATE.
        """
        if not user or user.is_deleted or not user.is_active:
            raise IneligibleCandidateError("User account is inactive or deleted.")

        if user.role != UserRole.CANDIDATE:
            raise IneligibleCandidateError(
                f"Only candidate accounts are eligible to submit job applications (current role: {user.role.value})."
            )

    async def validate_job_eligibility(self, job_id: Union[UUID, str]) -> Job:
        """Validate that the target job exists, is active (not soft-deleted), and PUBLISHED.
        
        Args:
            job_id: Target job UUID or string.
            
        Returns:
            The validated Job entity.
            
        Raises:
            JobNotFoundError: If job does not exist or is soft-deleted.
            JobNotOpenForApplicationError: If job status is not PUBLISHED (e.g. DRAFT or CLOSED).
        """
        if isinstance(job_id, str):
            job_id = UUID(job_id)

        stmt = select(Job).where(Job.id == job_id, Job.is_deleted == False)
        result = await self.db.execute(stmt)
        job = result.scalar_one_or_none()

        if not job:
            raise JobNotFoundError(job_id=job_id)

        if job.status != JobStatus.PUBLISHED:
            raise JobNotOpenForApplicationError(
                f"Job posting is not open for applications (current status: {job.status.value})."
            )

        return job

    async def validate_resume_ownership(
        self, candidate_id: Union[UUID, str], resume_id: Optional[Union[UUID, str]]
    ) -> Optional[Resume]:
        """Validate that if a resume_id is supplied, it exists, is not deleted,
        and belongs to the candidate through their CandidateProfile.
        
        Ownership chain:
            User (candidate_id) -> CandidateProfile (user_id) -> Resume (candidate_profile_id)
            
        Args:
            candidate_id: User UUID of the candidate.
            resume_id: Optional UUID of the resume to attach.
            
        Returns:
            The validated Resume entity, or None if resume_id was not provided.
            
        Raises:
            InvalidResumeAttachmentError: If resume does not exist, is soft-deleted,
                                          or does not belong to the candidate.
        """
        if resume_id is None:
            return None

        if isinstance(candidate_id, str):
            candidate_id = UUID(candidate_id)
        if isinstance(resume_id, str):
            resume_id = UUID(resume_id)

        # Query Resume joined with CandidateProfile to verify ownership directly in SQL
        stmt = (
            select(Resume)
            .join(CandidateProfile, Resume.candidate_profile_id == CandidateProfile.id)
            .where(
                Resume.id == resume_id,
                Resume.is_deleted == False,
                CandidateProfile.user_id == candidate_id,
                CandidateProfile.is_deleted == False,
            )
        )
        result = await self.db.execute(stmt)
        resume = result.scalar_one_or_none()

        if not resume:
            raise InvalidResumeAttachmentError(
                "The selected resume does not exist or does not belong to your candidate account."
            )

        return resume

    async def validate_not_duplicate(
        self, candidate_id: Union[UUID, str], job_id: Union[UUID, str]
    ) -> None:
        """Verify that the candidate has not already submitted an active application for this job.
        
        Matches the database-level unique constraint uq_applications_candidate_id_job_id.
        
        Args:
            candidate_id: Candidate user UUID.
            job_id: Target job UUID.
            
        Raises:
            DuplicateApplicationError: If an application already exists for this pair.
        """
        if isinstance(candidate_id, str):
            candidate_id = UUID(candidate_id)
        if isinstance(job_id, str):
            job_id = UUID(job_id)

        stmt = select(Application).where(
            Application.candidate_id == candidate_id,
            Application.job_id == job_id,
            Application.is_deleted == False,
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            raise DuplicateApplicationError(
                "You have already submitted an application for this job posting."
            )

    async def validate_application_submission(
        self,
        user: User,
        job_id: Union[UUID, str],
        resume_id: Optional[Union[UUID, str]] = None,
    ) -> Job:
        """Composite validation running all application submission rules:
        1. Candidate eligibility
        2. Job eligibility (active & published)
        3. Resume ownership (belongs to user)
        4. Duplicate prevention
        
        Returns:
            The validated Job entity.
        """
        self.validate_candidate_eligibility(user)
        job = await self.validate_job_eligibility(job_id)
        await self.validate_resume_ownership(candidate_id=user.id, resume_id=resume_id)
        await self.validate_not_duplicate(candidate_id=user.id, job_id=job.id)
        return job
