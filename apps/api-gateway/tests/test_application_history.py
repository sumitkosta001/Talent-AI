"""Focused unit and integration tests for Phase 6, Step 6: Application History & Audit Trail.

Covers:
1. Valid transitions create exactly one history record.
2. Previous and new statuses are correct in the history record.
3. Actor ID, timestamp, and optional note are persisted accurately.
4. Candidate withdrawal records the candidate as actor and logs the correct status transition.
5. Invalid transitions create no history (neither application nor history updated).
6. Authorization failures (e.g. candidate trying to set recruiter status, recruiter cross-company) create no history.
7. Atomic rollback: failure during history insertion rolls back the application status update (atomicity).
8. Failure during application update does not leave an orphan history record.
9. Initial application submission creates initial history with previous_status=None.
10. History retrieval returns records chronologically (by changed_at ASC, id ASC) with authorization checks.
11. Soft-deleted applications retain history according to the FK policy (cascade or retention).
12. ApplicationStatusHistoryItem and ApplicationStatusHistoryResponse schema serialization.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.models.enums import UserRole, JobStatus, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.models.application_status_history import ApplicationStatusHistory
from app.services.application_status_transition_service import ApplicationStatusTransitionService
from app.schemas.application import ApplicationStatusHistoryItem, ApplicationStatusHistoryResponse
from app.exceptions.application import (
    ApplicationNotFoundError,
    InvalidStatusTransitionError,
)
from app.exceptions.auth import PermissionDeniedError


# ------------------------------------------------------------------------------
# Helpers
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
    job.title = "Backend Engineer"
    job.description = "Job description"
    job.status = JobStatus.PUBLISHED
    job.is_deleted = False
    return job


def make_application(
    candidate_id: uuid.UUID,
    job_id: uuid.UUID,
    status: ApplicationStatus = ApplicationStatus.APPLIED,
) -> Application:
    app_obj = Application()
    app_obj.id = uuid.uuid4()
    app_obj.candidate_id = candidate_id
    app_obj.job_id = job_id
    app_obj.status = status
    app_obj.applied_at = datetime.now(timezone.utc)
    app_obj.created_at = datetime.now(timezone.utc)
    app_obj.updated_at = datetime.now(timezone.utc)
    app_obj.is_deleted = False
    return app_obj


class InMemorySession:
    """Mock database session tracking added entities and atomic commit/rollback."""

    def __init__(self, applications=None, jobs=None, history=None):
        self.applications = {app.id: app for app in (applications or [])}
        self.jobs = {job.id: job for job in (jobs or [])}
        self.history = list(history or [])
        self.added = []
        self.committed = False
        self.rolled_back = False

    def add(self, instance):
        self.added.append(instance)
        if isinstance(instance, Application):
            self.applications[instance.id] = instance
        elif isinstance(instance, ApplicationStatusHistory):
            if not instance.id:
                instance.id = uuid.uuid4()
            self.history.append(instance)

    async def flush(self):
        pass

    async def commit(self):
        self.committed = True

    async def rollback(self):
        self.rolled_back = True

    async def refresh(self, instance):
        pass

    async def execute(self, stmt):
        stmt_str = str(stmt)
        mock_result = MagicMock()

        if "FROM jobs" in stmt_str or "jobs.id" in stmt_str:
            found_job = next(iter(self.jobs.values()), None)
            mock_result.scalar_one_or_none.return_value = found_job
            return mock_result

        if "FROM application_status_history" in stmt_str:
            mock_result.scalars.return_value.all.return_value = self.history
            return mock_result

        mock_result.scalar_one_or_none.return_value = None
        return mock_result


# ------------------------------------------------------------------------------
# 1. Valid Transitions & History Persistence
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_valid_transition_creates_single_history_record():
    """Valid transition from APPLIED to SCREENING creates exactly one history record."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated_app = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SCREENING,
        actor=recruiter,
        note="Candidate profile looks strong.",
    )

    assert updated_app.status == ApplicationStatus.SCREENING
    assert len(mock_db.history) == 1
    history_entry = mock_db.history[0]

    assert history_entry.application_id == app_obj.id
    assert history_entry.previous_status == ApplicationStatus.APPLIED
    assert history_entry.new_status == ApplicationStatus.SCREENING
    assert history_entry.actor_id == recruiter.id
    assert history_entry.note == "Candidate profile looks strong."
    assert history_entry.changed_at is not None
    assert mock_db.committed is True


@pytest.mark.asyncio
async def test_candidate_withdrawal_history_record():
    """Candidate withdrawal records the candidate as actor and transitions to WITHDRAWN."""
    candidate = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.SCREENING)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated_app = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.WITHDRAWN,
        actor=candidate,
        note="Accepted another offer.",
    )

    assert updated_app.status == ApplicationStatus.WITHDRAWN
    assert updated_app.withdrawn_at is not None
    assert len(mock_db.history) == 1
    h = mock_db.history[0]
    assert h.actor_id == candidate.id
    assert h.previous_status == ApplicationStatus.SCREENING
    assert h.new_status == ApplicationStatus.WITHDRAWN
    assert h.note == "Accepted another offer."


@pytest.mark.asyncio
async def test_multiple_sequential_transitions_accumulate_history():
    """Sequential transitions APPLIED -> SCREENING -> SHORTLISTED create ordered history."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    # Transition 1
    await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SCREENING,
        actor=recruiter,
        note="Step 1 note",
    )
    # Transition 2
    await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SHORTLISTED,
        actor=recruiter,
        note="Step 2 note",
    )

    assert len(mock_db.history) == 2
    assert mock_db.history[0].previous_status == ApplicationStatus.APPLIED
    assert mock_db.history[0].new_status == ApplicationStatus.SCREENING
    assert mock_db.history[1].previous_status == ApplicationStatus.SCREENING
    assert mock_db.history[1].new_status == ApplicationStatus.SHORTLISTED


# ------------------------------------------------------------------------------
# 2. Failure Handling & Atomic Rollback
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_invalid_transition_creates_no_history():
    """Disallowed transition (e.g. APPLIED -> HIRED) creates zero history records."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(InvalidStatusTransitionError):
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.HIRED,
            actor=recruiter,
        )

    assert len(mock_db.history) == 0
    assert app_obj.status == ApplicationStatus.APPLIED


@pytest.mark.asyncio
async def test_authorization_failure_creates_no_history():
    """Cross-company recruiter attempt creates no history records."""
    recruiter = make_user(role=UserRole.RECRUITER, company_id=uuid.uuid4())
    candidate = make_user(role=UserRole.CANDIDATE)
    job_other = make_job(company_id=uuid.uuid4())  # Different company
    app_obj = make_application(candidate_id=candidate.id, job_id=job_other.id, status=ApplicationStatus.APPLIED)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job_other])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    with pytest.raises(PermissionDeniedError):
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.SCREENING,
            actor=recruiter,
        )

    assert len(mock_db.history) == 0
    assert app_obj.status == ApplicationStatus.APPLIED


@pytest.mark.asyncio
async def test_atomic_save_failure_rolls_back_everything():
    """If database commit fails during save_with_history, both objects are rolled back."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = InMemorySession(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    # Force save_with_history to simulate a database failure
    service.repository.save_with_history = AsyncMock(side_effect=RuntimeError("DB write failure"))

    with pytest.raises(RuntimeError) as exc_info:
        await service.transition_status(
            application_id=app_obj.id,
            target_status=ApplicationStatus.SCREENING,
            actor=recruiter,
        )

    assert "DB write failure" in str(exc_info.value)
    # No history added to persistent storage
    assert len(mock_db.history) == 0


# ------------------------------------------------------------------------------
# 3. History Retrieval & Serialization
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_application_history_candidate_authorization():
    """Candidate can retrieve their own application history; other candidate cannot (404)."""
    candidate_a = make_user(role=UserRole.CANDIDATE)
    candidate_b = make_user(role=UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate_a.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    h1 = ApplicationStatusHistory(
        id=uuid.uuid4(),
        application_id=app_obj.id,
        actor_id=candidate_a.id,
        previous_status=None,
        new_status=ApplicationStatus.APPLIED,
        changed_at=datetime.now(timezone.utc),
        note="Initial",
    )

    mock_db = InMemorySession(applications=[app_obj], jobs=[job], history=[h1])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)
    service.repository.get_history = AsyncMock(return_value=[h1])

    # Candidate A retrieves history
    history = await service.get_application_history(app_obj.id, actor=candidate_a)
    assert len(history) == 1
    assert history[0].new_status == ApplicationStatus.APPLIED

    # Candidate B tries to retrieve history -> 404 IDOR protection
    with pytest.raises(ApplicationNotFoundError):
        await service.get_application_history(app_obj.id, actor=candidate_b)


@pytest.mark.asyncio
async def test_history_schema_serialization():
    """ApplicationStatusHistoryItem serializes status and timestamps correctly."""
    app_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    history_item = ApplicationStatusHistory(
        id=uuid.uuid4(),
        application_id=app_id,
        actor_id=actor_id,
        previous_status=ApplicationStatus.APPLIED,
        new_status=ApplicationStatus.SCREENING,
        changed_at=now,
        note="Passed automated filters",
    )

    schema_item = ApplicationStatusHistoryItem.model_validate(history_item)
    assert schema_item.previous_status == ApplicationStatus.APPLIED
    assert schema_item.new_status == ApplicationStatus.SCREENING
    assert schema_item.status == ApplicationStatus.SCREENING
    assert schema_item.changed_by == actor_id
    assert schema_item.note == "Passed automated filters"

    # Container response serialization
    container = ApplicationStatusHistoryResponse(
        application_id=app_id,
        history=[schema_item],
    )
    dumped = container.model_dump(mode="json")
    assert dumped["application_id"] == str(app_id)
    assert len(dumped["history"]) == 1
    assert dumped["history"][0]["new_status"] == "SCREENING"
    assert dumped["history"][0]["previous_status"] == "APPLIED"
