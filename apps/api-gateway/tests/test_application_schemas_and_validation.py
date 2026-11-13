"""Unit tests for Application Pydantic Schemas and Reusable Validation Logic.

Covers:
- UUID validation (valid, invalid strings)
- Missing required fields
- Cover letter normalization, length boundaries (<= 5,000 chars, > 5,000 chars rejected)
- Blank cover letter normalization to None
- ApplicationStatus enum normalization (case-insensitive) and invalid status values
- Response serialization from SQLAlchemy Application model instances
- ApplicationValidator tests with mock/session objects:
    - Candidate eligibility (valid candidate vs recruiter/admin vs inactive/deleted user)
    - Job eligibility (published vs draft vs closed vs deleted vs non-existent)
    - Resume ownership (owned resume vs other candidate's resume vs missing resume)
    - Duplicate application prevention
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import pytest
from pydantic import ValidationError

from app.models.enums import ApplicationStatus, UserRole, JobStatus
from app.models.application import Application
from app.models.user import User
from app.models.job import Job
from app.models.resume import Resume
from app.schemas.application import (
    ApplicationCreate,
    ApplicationStatusUpdate,
    ApplicationResponse,
    ApplicationPaginatedResponse,
    ApplicationStatusHistoryItem,
    ApplicationStatusHistoryResponse,
)
from app.services.application_validator import ApplicationValidator
from app.exceptions.application import (
    IneligibleCandidateError,
    JobNotOpenForApplicationError,
    InvalidResumeAttachmentError,
    DuplicateApplicationError,
)
from app.exceptions.jobs import JobNotFoundError


# ==============================================================================
# 1. Pydantic Schema Validation Tests
# ==============================================================================

def test_application_create_valid():
    """Valid ApplicationCreate with job_id, resume_id, and cover_letter."""
    job_id = uuid.uuid4()
    resume_id = uuid.uuid4()
    payload = ApplicationCreate(
        job_id=job_id,
        resume_id=resume_id,
        cover_letter="I am very excited about this role and have 5 years experience.",
    )
    assert payload.job_id == job_id
    assert payload.resume_id == resume_id
    assert payload.cover_letter == "I am very excited about this role and have 5 years experience."


def test_application_create_minimal():
    """Valid ApplicationCreate with only mandatory job_id."""
    job_id = uuid.uuid4()
    payload = ApplicationCreate(job_id=job_id)
    assert payload.job_id == job_id
    assert payload.resume_id is None
    assert payload.cover_letter is None


def test_application_create_invalid_uuid():
    """Invalid UUID string fails validation."""
    with pytest.raises(ValidationError) as exc:
        ApplicationCreate(job_id="not-a-valid-uuid")  # type: ignore
    assert "job_id" in str(exc.value)


def test_application_create_optional_job_id():
    """Omitted job_id defaults to None, allowing path parameter resolution."""
    payload = ApplicationCreate()
    assert payload.job_id is None


def test_cover_letter_blank_normalized_to_none():
    """Whitespace-only cover letter normalizes to None."""
    job_id = uuid.uuid4()
    payload = ApplicationCreate(job_id=job_id, cover_letter="    \n\t   ")
    assert payload.cover_letter is None


def test_cover_letter_trimmed():
    """Leading and trailing whitespace is stripped."""
    job_id = uuid.uuid4()
    payload = ApplicationCreate(job_id=job_id, cover_letter="   Hello world!   ")
    assert payload.cover_letter == "Hello world!"


def test_cover_letter_max_length_boundary():
    """Cover letter of exactly 5,000 characters is accepted."""
    job_id = uuid.uuid4()
    text = "A" * 5000
    payload = ApplicationCreate(job_id=job_id, cover_letter=text)
    assert len(payload.cover_letter or "") == 5000


def test_cover_letter_exceeds_max_length():
    """Cover letter exceeding 5,000 characters is rejected."""
    job_id = uuid.uuid4()
    text = "A" * 5001
    with pytest.raises(ValidationError) as exc:
        ApplicationCreate(job_id=job_id, cover_letter=text)
    assert "cover_letter" in str(exc.value)


def test_application_status_update_valid_enum():
    """Valid status updates with ApplicationStatus enum members."""
    update = ApplicationStatusUpdate(status=ApplicationStatus.REVIEWED)
    assert update.status == ApplicationStatus.REVIEWED


def test_application_status_update_case_insensitive_normalization():
    """Status strings in uppercase or lowercase normalize correctly."""
    assert ApplicationStatusUpdate(status="APPLIED").status == ApplicationStatus.APPLIED  # type: ignore
    assert ApplicationStatusUpdate(status="reviewed").status == ApplicationStatus.REVIEWED  # type: ignore
    assert ApplicationStatusUpdate(status="INTERVIEWED").status == ApplicationStatus.INTERVIEWED  # type: ignore
    assert ApplicationStatusUpdate(status="rejected").status == ApplicationStatus.REJECTED  # type: ignore
    assert ApplicationStatusUpdate(status="ACCEPTED").status == ApplicationStatus.ACCEPTED  # type: ignore


def test_application_status_update_invalid_status():
    """Arbitrary unsupported status string is rejected."""
    with pytest.raises(ValidationError) as exc:
        ApplicationStatusUpdate(status="HIRED_IMMEDIATELY")  # type: ignore
    assert "status" in str(exc.value)


# ==============================================================================
# 2. Response Serialization Tests
# ==============================================================================

def test_application_response_serialization_from_orm():
    """ApplicationResponse serializes correctly from an Application ORM model."""
    app_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    job_id = uuid.uuid4()
    resume_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    app_instance = Application(
        id=app_id,
        candidate_id=candidate_id,
        job_id=job_id,
        resume_id=resume_id,
        status=ApplicationStatus.APPLIED,
        cover_letter="My cover letter",
        applied_at=now,
        updated_at=now,
        withdrawn_at=None,
    )

    resp = ApplicationResponse.model_validate(app_instance)
    assert resp.id == app_id
    assert resp.candidate_id == candidate_id
    assert resp.job_id == job_id
    assert resp.resume_id == resume_id
    assert resp.cover_letter == "My cover letter"
    assert resp.withdrawn_at is None

    # Serialization to dict/json formats status as uppercase string
    dump = resp.model_dump()
    assert dump["status"] == "APPLIED"


def test_application_paginated_response():
    """ApplicationPaginatedResponse wraps list items and pagination metadata."""
    app_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    job_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    item = ApplicationResponse(
        id=app_id,
        candidate_id=candidate_id,
        job_id=job_id,
        resume_id=None,
        status=ApplicationStatus.REVIEWED,
        cover_letter=None,
        applied_at=now,
        updated_at=now,
        withdrawn_at=None,
    )

    paginated = ApplicationPaginatedResponse(
        items=[item],
        total=1,
        page=1,
        size=10,
        total_pages=1,
    )
    assert len(paginated.items) == 1
    assert paginated.total == 1
    assert paginated.page == 1
    assert paginated.items[0].status == ApplicationStatus.REVIEWED


def test_application_status_history_schemas():
    """Status history item and container schemas serialize cleanly."""
    app_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    history_item = ApplicationStatusHistoryItem(
        status=ApplicationStatus.INTERVIEWED,
        changed_at=now,
        changed_by=actor_id,
        note="Candidate scheduled for technical round.",
    )
    history_resp = ApplicationStatusHistoryResponse(
        application_id=app_id,
        history=[history_item],
    )
    assert history_resp.application_id == app_id
    assert len(history_resp.history) == 1
    dump = history_resp.model_dump()
    assert dump["history"][0]["status"] == "INTERVIEWED"
    assert dump["history"][0]["note"] == "Candidate scheduled for technical round."


# ==============================================================================
# 3. ApplicationValidator Reusable Business Rules Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_validate_candidate_eligibility_success():
    """Active CANDIDATE role user passes eligibility check."""
    user = User(
        id=uuid.uuid4(),
        role=UserRole.CANDIDATE,
        is_active=True,
        is_deleted=False,
    )
    mock_db = AsyncMock()
    validator = ApplicationValidator(mock_db)
    # Should not raise
    validator.validate_candidate_eligibility(user)


@pytest.mark.asyncio
async def test_validate_candidate_eligibility_recruiter_rejected():
    """RECRUITER role user is rejected from applying."""
    user = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        is_active=True,
        is_deleted=False,
    )
    mock_db = AsyncMock()
    validator = ApplicationValidator(mock_db)
    with pytest.raises(IneligibleCandidateError) as exc:
        validator.validate_candidate_eligibility(user)
    assert "Only candidate accounts" in str(exc.value)


@pytest.mark.asyncio
async def test_validate_candidate_eligibility_inactive_or_deleted():
    """Inactive or deleted user is rejected."""
    mock_db = AsyncMock()
    validator = ApplicationValidator(mock_db)

    inactive_user = User(
        id=uuid.uuid4(),
        role=UserRole.CANDIDATE,
        is_active=False,
        is_deleted=False,
    )
    with pytest.raises(IneligibleCandidateError):
        validator.validate_candidate_eligibility(inactive_user)

    deleted_user = User(
        id=uuid.uuid4(),
        role=UserRole.CANDIDATE,
        is_active=True,
        is_deleted=True,
    )
    with pytest.raises(IneligibleCandidateError):
        validator.validate_candidate_eligibility(deleted_user)


@pytest.mark.asyncio
async def test_validate_job_eligibility_published_job():
    """Published, active job passes eligibility check."""
    job_id = uuid.uuid4()
    job = Job(
        id=job_id,
        status=JobStatus.PUBLISHED,
        is_deleted=False,
    )
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = job
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    validated_job = await validator.validate_job_eligibility(job_id)
    assert validated_job.id == job_id


@pytest.mark.asyncio
async def test_validate_job_eligibility_not_found():
    """Missing or deleted job raises JobNotFoundError."""
    job_id = uuid.uuid4()
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    with pytest.raises(JobNotFoundError):
        await validator.validate_job_eligibility(job_id)


@pytest.mark.asyncio
async def test_validate_job_eligibility_draft_or_closed_rejected():
    """Draft or closed job raises JobNotOpenForApplicationError."""
    job_id = uuid.uuid4()
    draft_job = Job(id=job_id, status=JobStatus.DRAFT, is_deleted=False)
    closed_job = Job(id=job_id, status=JobStatus.CLOSED, is_deleted=False)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    validator = ApplicationValidator(mock_db)

    mock_result.scalar_one_or_none.return_value = draft_job
    mock_db.execute.return_value = mock_result
    with pytest.raises(JobNotOpenForApplicationError):
        await validator.validate_job_eligibility(job_id)

    mock_result.scalar_one_or_none.return_value = closed_job
    mock_db.execute.return_value = mock_result
    with pytest.raises(JobNotOpenForApplicationError):
        await validator.validate_job_eligibility(job_id)


@pytest.mark.asyncio
async def test_validate_resume_ownership_none_is_valid():
    """Optional resume_id=None passes without query."""
    mock_db = AsyncMock()
    validator = ApplicationValidator(mock_db)
    result = await validator.validate_resume_ownership(uuid.uuid4(), None)
    assert result is None
    mock_db.execute.assert_not_called()


@pytest.mark.asyncio
async def test_validate_resume_ownership_valid():
    """Resume matching candidate returns the Resume object."""
    candidate_id = uuid.uuid4()
    resume_id = uuid.uuid4()
    resume = Resume(id=resume_id, is_deleted=False)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = resume
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    res = await validator.validate_resume_ownership(candidate_id, resume_id)
    assert res is not None
    assert res.id == resume_id


@pytest.mark.asyncio
async def test_validate_resume_ownership_invalid_or_not_owned():
    """Resume not belonging to candidate raises InvalidResumeAttachmentError."""
    candidate_id = uuid.uuid4()
    resume_id = uuid.uuid4()

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    with pytest.raises(InvalidResumeAttachmentError) as exc:
        await validator.validate_resume_ownership(candidate_id, resume_id)
    assert "does not exist or does not belong" in str(exc.value)


@pytest.mark.asyncio
async def test_validate_not_duplicate_success():
    """No existing application allows submission."""
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    # Should not raise
    await validator.validate_not_duplicate(uuid.uuid4(), uuid.uuid4())


@pytest.mark.asyncio
async def test_validate_not_duplicate_conflict_raises():
    """Existing application raises DuplicateApplicationError."""
    candidate_id = uuid.uuid4()
    job_id = uuid.uuid4()
    existing_app = Application(
        id=uuid.uuid4(),
        candidate_id=candidate_id,
        job_id=job_id,
        is_deleted=False,
    )

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing_app
    mock_db.execute.return_value = mock_result

    validator = ApplicationValidator(mock_db)
    with pytest.raises(DuplicateApplicationError) as exc:
        await validator.validate_not_duplicate(candidate_id, job_id)
    assert "already submitted an application" in str(exc.value)
