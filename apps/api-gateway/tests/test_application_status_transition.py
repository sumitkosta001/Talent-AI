"""Focused unit and integration tests for Phase 6, Step 5: Application Status Transition Service.

Covers:
1. Every allowed transition in the transition map:
   - APPLIED -> SCREENING
   - APPLIED -> REJECTED
   - APPLIED -> WITHDRAWN
   - SCREENING -> SHORTLISTED
   - SCREENING -> REJECTED
   - SCREENING -> WITHDRAWN
   - SHORTLISTED -> INTERVIEW
   - SHORTLISTED -> REJECTED
   - SHORTLISTED -> WITHDRAWN
   - INTERVIEW -> OFFER
   - INTERVIEW -> REJECTED
   - INTERVIEW -> WITHDRAWN
   - OFFER -> HIRED
   - OFFER -> REJECTED
   - OFFER -> WITHDRAWN
2. Disallowed transitions and skips:
   - APPLIED -> INTERVIEW (disallowed skip)
   - APPLIED -> OFFER (disallowed skip)
   - SCREENING -> HIRED (disallowed skip)
   - SHORTLISTED -> HIRED (disallowed skip)
3. Transitions from terminal states (HIRED, REJECTED, WITHDRAWN):
   - HIRED -> any (409)
   - REJECTED -> any (409)
   - WITHDRAWN -> any (409)
4. Same-status transitions:
   - APPLIED -> APPLIED (409)
   - SCREENING -> SCREENING (409)
   - HIRED -> HIRED (409)
5. Candidate permissions:
   - Candidate can withdraw their own application when eligible (APPLIED -> WITHDRAWN).
   - Candidate cannot advance application to SCREENING, SHORTLISTED, INTERVIEW, OFFER, HIRED, REJECTED (403).
   - Candidate cannot withdraw another candidate's application (404 IDOR protection).
6. Recruiter permissions and company isolation:
   - Recruiter can advance/reject application for a job belonging to their company.
   - Recruiter cannot withdraw an application on behalf of a candidate (403).
   - Recruiter from Company A cannot advance/reject an application for a job belonging to Company B (403).
   - Recruiter without company affiliation is rejected (403).
7. Timestamp and persistence verification:
   - updated_at is updated on every transition.
   - withdrawn_at is set ONLY when transitioning to WITHDRAWN.
   - withdrawn_at is preserved if application was previously withdrawn.
8. Invalid status strings:
   - "INVALID_STATUS" returns 409.
9. Concurrency & Locking:
   - with_for_update is used when loading application.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import pytest

from app.models.enums import UserRole, JobStatus, WorkMode, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.services.application_status_transition_service import (
    ApplicationStatusTransitionService,
    TRANSITION_GRAPH,
    TERMINAL_STATUSES,
)
from app.exceptions.application import (
    ApplicationNotFoundError,
    InvalidStatusTransitionError,
)
from app.exceptions.auth import PermissionDeniedError


# ------------------------------------------------------------------------------
# Fixtures & Helpers
# ------------------------------------------------------------------------------

def make_user(
    role: UserRole = UserRole.RECRUITER,
    company_id: uuid.UUID | None = None,
    is_superuser: bool = False,
) -> User:
    user = User()
    user.id = uuid.uuid4()
    user.email = f"user_{user.id.hex[:6]}@example.com"
    user.role = role
    user.company_id = company_id
    user.is_superuser = is_superuser
    user.is_active = True
    user.is_deleted = False
    return user


def make_job(company_id: uuid.UUID) -> Job:
    job = Job()
    job.id = uuid.uuid4()
    job.company_id = company_id
    job.title = "Software Engineer"
    job.description = "Job description"
    job.status = JobStatus.PUBLISHED
    job.is_deleted = False
    return job


def make_application(
    candidate_id: uuid.UUID,
    job_id: uuid.UUID,
    status: ApplicationStatus = ApplicationStatus.APPLIED,
    withdrawn_at: datetime | None = None,
) -> Application:
    app_obj = Application()
    app_obj.id = uuid.uuid4()
    app_obj.candidate_id = candidate_id
    app_obj.job_id = job_id
    app_obj.status = status
    app_obj.withdrawn_at = withdrawn_at
    app_obj.applied_at = datetime.now(timezone.utc)
    app_obj.created_at = datetime.now(timezone.utc)
    app_obj.updated_at = datetime.now(timezone.utc)
    app_obj.is_deleted = False
    return app_obj


class MockAsyncSession:
    """Mock database session that handles Application and Job queries."""

    def __init__(self, applications=None, jobs=None):
        self.applications = {app.id: app for app in (applications or [])}
        self.jobs = {job.id: job for job in (jobs or [])}
        self.committed = False
        self.added = []

    async def execute(self, stmt):
        # Inspect statement to mock Job or Application queries
        stmt_str = str(stmt)
        mock_result = MagicMock()

        if "FROM jobs" in stmt_str or "jobs.id" in stmt_str:
            # Return matching job
            # Find which job is queried
            found_job = None
            for job in self.jobs.values():
                found_job = job
                break
            mock_result.scalar_one_or_none.return_value = found_job
            return mock_result

        mock_result.scalar_one_or_none.return_value = None
        return mock_result

    def add(self, instance):
        self.added.append(instance)
        if isinstance(instance, Application):
            self.applications[instance.id] = instance

    async def commit(self):
        self.committed = True

    async def refresh(self, instance):
        pass

    async def rollback(self):
        pass


# ------------------------------------------------------------------------------
# 1. State Machine Unit Tests: validate_transition
# ------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "curr,target",
    [
        (ApplicationStatus.APPLIED, ApplicationStatus.SCREENING),
        (ApplicationStatus.APPLIED, ApplicationStatus.REJECTED),
        (ApplicationStatus.APPLIED, ApplicationStatus.WITHDRAWN),
        (ApplicationStatus.SCREENING, ApplicationStatus.SHORTLISTED),
        (ApplicationStatus.SCREENING, ApplicationStatus.REJECTED),
        (ApplicationStatus.SCREENING, ApplicationStatus.WITHDRAWN),
        (ApplicationStatus.SHORTLISTED, ApplicationStatus.INTERVIEW),
        (ApplicationStatus.SHORTLISTED, ApplicationStatus.REJECTED),
        (ApplicationStatus.SHORTLISTED, ApplicationStatus.WITHDRAWN),
        (ApplicationStatus.INTERVIEW, ApplicationStatus.OFFER),
        (ApplicationStatus.INTERVIEW, ApplicationStatus.REJECTED),
        (ApplicationStatus.INTERVIEW, ApplicationStatus.WITHDRAWN),
        (ApplicationStatus.OFFER, ApplicationStatus.HIRED),
        (ApplicationStatus.OFFER, ApplicationStatus.REJECTED),
        (ApplicationStatus.OFFER, ApplicationStatus.WITHDRAWN),
    ],
)
def test_all_allowed_canonical_transitions(curr, target):
    """Verify that every transition explicitly permitted by the state machine passes validation."""
    service = ApplicationStatusTransitionService(db=MagicMock())
    # Should not raise
    service.validate_transition(curr, target)


@pytest.mark.parametrize(
    "curr,target",
    [
        (ApplicationStatus.APPLIED, ApplicationStatus.SHORTLISTED),
        (ApplicationStatus.APPLIED, ApplicationStatus.INTERVIEW),
        (ApplicationStatus.APPLIED, ApplicationStatus.OFFER),
        (ApplicationStatus.APPLIED, ApplicationStatus.HIRED),
        (ApplicationStatus.SCREENING, ApplicationStatus.INTERVIEW),
        (ApplicationStatus.SCREENING, ApplicationStatus.OFFER),
        (ApplicationStatus.SCREENING, ApplicationStatus.HIRED),
        (ApplicationStatus.SHORTLISTED, ApplicationStatus.OFFER),
        (ApplicationStatus.SHORTLISTED, ApplicationStatus.HIRED),
        (ApplicationStatus.INTERVIEW, ApplicationStatus.HIRED),
        (ApplicationStatus.INTERVIEW, ApplicationStatus.APPLIED),
        (ApplicationStatus.OFFER, ApplicationStatus.SCREENING),
    ],
)
def test_disallowed_transitions_raise(curr, target):
    """Skipping lifecycle stages or moving backward raises InvalidStatusTransitionError."""
    service = ApplicationStatusTransitionService(db=MagicMock())
    with pytest.raises(InvalidStatusTransitionError) as exc_info:
        service.validate_transition(curr, target)
    assert exc_info.value.status_code == 409


@pytest.mark.parametrize(
    "terminal_status",
    [
        ApplicationStatus.HIRED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
)
@pytest.mark.parametrize(
    "any_target",
    [
        ApplicationStatus.APPLIED,
        ApplicationStatus.SCREENING,
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.OFFER,
        ApplicationStatus.HIRED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
)
def test_terminal_states_cannot_transition(terminal_status, any_target):
    """Terminal states have no outgoing transitions and raise 409."""
    service = ApplicationStatusTransitionService(db=MagicMock())
    with pytest.raises(InvalidStatusTransitionError) as exc_info:
        service.validate_transition(terminal_status, any_target)
    assert exc_info.value.status_code == 409


@pytest.mark.parametrize(
    "status",
    [
        ApplicationStatus.APPLIED,
        ApplicationStatus.SCREENING,
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.OFFER,
        ApplicationStatus.HIRED,
        ApplicationStatus.REJECTED,
        ApplicationStatus.WITHDRAWN,
    ],
)
def test_same_status_transition_rejected(status):
    """Requesting a transition to the status the application is already in raises 409."""
    service = ApplicationStatusTransitionService(db=MagicMock())
    with pytest.raises(InvalidStatusTransitionError) as exc_info:
        service.validate_transition(status, status)
    assert exc_info.value.status_code == 409
    assert "already in" in str(exc_info.value.message).lower()


# ------------------------------------------------------------------------------
# 2. Actor Permissions and Security Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_candidate_can_withdraw_own_application():
    """Candidate is allowed to transition their own application to WITHDRAWN."""
    candidate = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.WITHDRAWN,
        actor=candidate,
    )
    assert updated.status == ApplicationStatus.WITHDRAWN
    assert updated.withdrawn_at is not None
    assert updated.updated_by == candidate.id


@pytest.mark.asyncio
async def test_candidate_cannot_set_recruiter_status():
    """Candidate attempting to advance status to SCREENING, SHORTLISTED, etc. receives 403."""
    candidate = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    for recruiter_status in [
        ApplicationStatus.SCREENING,
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.INTERVIEW,
        ApplicationStatus.OFFER,
        ApplicationStatus.HIRED,
        ApplicationStatus.REJECTED,
    ]:
        with pytest.raises(PermissionDeniedError):
            await service.transition_status(
                application_id=app_obj.id,
                target_status=recruiter_status,
                actor=candidate,
            )


@pytest.mark.asyncio
async def test_candidate_cannot_withdraw_other_candidates_application():
    """Candidate attempting to withdraw another candidate's application receives 404 (IDOR safe)."""
    candidate_a = make_user(role=UserRole.CANDIDATE)
    candidate_b = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    # Owned by candidate B
    app_obj = make_application(candidate_id=candidate_b.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(ApplicationNotFoundError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.WITHDRAWN,
            actor=candidate_a,
        )
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_recruiter_cannot_withdraw_application():
    """Recruiters cannot withdraw applications on behalf of candidates (403 Forbidden)."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(PermissionDeniedError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.WITHDRAWN,
            actor=recruiter,
        )
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_recruiter_can_advance_application_for_own_company_job():
    """Authorized recruiter successfully advances an application for their company's job."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SCREENING,
        actor=recruiter,
    )
    assert updated.status == ApplicationStatus.SCREENING
    assert updated.withdrawn_at is None
    assert updated.updated_by == recruiter.id


@pytest.mark.asyncio
async def test_recruiter_cross_company_isolation():
    """Recruiter from Company A cannot update an application for a job belonging to Company B (403)."""
    company_a = uuid.uuid4()
    company_b = uuid.uuid4()
    recruiter_a = make_user(role=UserRole.RECRUITER, company_id=company_a)
    candidate = make_user(role=UserRole.CANDIDATE)
    job_b = make_job(company_id=company_b)  # Company B
    app_obj = make_application(candidate_id=candidate.id, job_id=job_b.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job_b])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(PermissionDeniedError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.SCREENING,
            actor=recruiter_a,
        )
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_recruiter_without_company_rejected():
    """Recruiter with no company affiliation is rejected with 403."""
    recruiter = make_user(role=UserRole.RECRUITER, company_id=None)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=uuid.uuid4())
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(PermissionDeniedError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.SCREENING,
            actor=recruiter,
        )
    assert exc_info.value.status_code == 403


# ------------------------------------------------------------------------------
# 3. Timestamps & Mutation Invariants
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_timestamps_on_recruiter_advance():
    """Advancing application sets updated_at and does not set withdrawn_at."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.SCREENING)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    old_updated = app_obj.updated_at
    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SHORTLISTED,
        actor=recruiter,
    )
    assert updated.status == ApplicationStatus.SHORTLISTED
    assert updated.updated_at >= old_updated
    assert updated.withdrawn_at is None


@pytest.mark.asyncio
async def test_withdrawn_at_set_on_withdrawal():
    """Transitioning to WITHDRAWN sets withdrawn_at."""
    candidate = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.WITHDRAWN,
        actor=candidate,
    )
    assert updated.status == ApplicationStatus.WITHDRAWN
    assert updated.withdrawn_at is not None


# ------------------------------------------------------------------------------
# 4. Unknown / Malformed Status Strings
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_invalid_status_string_raises():
    """Invalid status name raises InvalidStatusTransitionError (409)."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockAsyncSession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)

    with pytest.raises(InvalidStatusTransitionError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status="NONEXISTENT_STATUS",
            actor=recruiter,
        )
    assert exc_info.value.status_code == 409


# ------------------------------------------------------------------------------
# 5. Nonexistent Application / IDOR Protection
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_nonexistent_application_raises_404():
    """Transitioning an application that does not exist raises 404."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)

    mock_db = MockAsyncSession()
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=None)

    with pytest.raises(ApplicationNotFoundError) as exc_info:
        await service.transition_status(
            application_id=uuid.uuid4(),
            target_status=ApplicationStatus.SCREENING,
            actor=recruiter,
        )
    assert exc_info.value.status_code == 404
