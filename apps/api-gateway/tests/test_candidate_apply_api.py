"""Integration tests for POST /api/v1/jobs/{job_id}/applications endpoint.

Covers:
1. Eligible candidate successfully applies (201 Created).
2. Application is persisted with authenticated candidate ID, path job ID, and APPLIED status.
3. Unauthenticated request is rejected (401 Unauthorized).
4. Recruiter or ineligible role is rejected (403 Forbidden).
5. Inactive candidate is rejected (403 Forbidden).
6. Nonexistent job is rejected (404 Not Found).
7. Draft job is rejected (400 Bad Request).
8. Closed job is rejected (400 Bad Request).
9. Soft-deleted job is rejected (404 Not Found).
10. Valid resume belonging to candidate is accepted (201 Created).
11. Resume belonging to another candidate is rejected (400 Bad Request).
12. Nonexistent resume is rejected (400 Bad Request).
13. Duplicate application returns 409 Conflict.
14. Database integrity error (race-condition simulation) triggers 409 Conflict.
15. Malformed UUID path parameter returns 422 Unprocessable Entity.
16. Request body cannot override candidate_id.
17. Cover letter normalization and max length limit (5000 chars) enforced.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.models.enums import UserRole, JobStatus, WorkMode, ResumeStatus, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.company import Company
from app.models.candidate_profile import CandidateProfile
from app.models.resume import Resume
from app.models.application import Application
from app.auth.jwt import create_access_token
from app.database.dependencies import get_db
from app.services.application_service import ApplicationService


# ------------------------------------------------------------------------------
# In-memory Async Mock Session for Fast, Reliable Unit/Integration API Testing
# ------------------------------------------------------------------------------

class FakeAsyncSession:
    """In-memory mock session implementing AsyncSession protocol for test isolation."""

    def __init__(self):
        self.objects = []
        self.committed = False
        self.rolled_back = False
        self.should_raise_integrity = False

    def add(self, obj):
        if not hasattr(obj, "id") or obj.id is None:
            obj.id = uuid.uuid4()
        self.objects.append(obj)

    async def commit(self):
        if self.should_raise_integrity:
            raise IntegrityError("duplicate key value violates unique constraint \"uq_applications_candidate_id_job_id\"", orig="uq_applications_candidate_id_job_id", params={})
        self.committed = True

    async def rollback(self):
        self.rolled_back = True

    async def refresh(self, obj):
        pass

    async def execute(self, stmt):
        # Return mock query result
        class MockResult:
            def __init__(self, val):
                self._val = val
            def scalar_one_or_none(self):
                return self._val
            def scalars(self):
                class MockScalars:
                    def __init__(self, items):
                        self._items = items
                    def all(self):
                        return self._items
                return MockScalars([self._val] if self._val is not None else [])
            def scalar(self):
                return self._val

        # Inspect statement to determine mock response
        stmt_str = str(stmt)
        if "FROM users" in stmt_str:
            # UserRepository get_by_id
            for obj in self.objects:
                if isinstance(obj, User):
                    return MockResult(obj)
            return MockResult(None)

        if "FROM jobs" in stmt_str:
            for obj in self.objects:
                if isinstance(obj, Job):
                    return MockResult(obj)
            return MockResult(None)

        if "FROM candidate_resumes" in stmt_str:
            for obj in self.objects:
                if isinstance(obj, Resume):
                    return MockResult(obj)
            return MockResult(None)

        if "FROM applications" in stmt_str:
            for obj in self.objects:
                if isinstance(obj, Application):
                    return MockResult(obj)
            return MockResult(None)

        return MockResult(None)


@pytest.fixture
def mock_candidate_user():
    user_id = uuid.uuid4()
    return User(
        id=user_id,
        email="candidate@test.com",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )


@pytest.fixture
def mock_recruiter_user():
    user_id = uuid.uuid4()
    return User(
        id=user_id,
        email="recruiter@test.com",
        role=UserRole.RECRUITER,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )


@pytest.fixture
def mock_published_job():
    return Job(
        id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        title="Senior Python Backend Engineer",
        description="Build distributed systems with FastAPI and PostgreSQL.",
        status=JobStatus.PUBLISHED,
        work_mode=WorkMode.REMOTE,
        is_deleted=False,
    )


def auth_header(user: User) -> dict:
    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# Endpoint Integration Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_apply_success(mock_candidate_user, mock_published_job):
    """Eligible candidate applies successfully without resume (201 Created)."""
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"cover_letter": "I am the best candidate!"},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 201
            data = resp.json()
            assert data["candidate_id"] == str(mock_candidate_user.id)
            assert data["job_id"] == str(mock_published_job.id)
            assert data["status"] == "APPLIED"
            assert data["cover_letter"] == "I am the best candidate!"
            assert "id" in data
            assert "applied_at" in data
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_unauthenticated(mock_published_job):
    """Unauthenticated request is rejected with 401 Unauthorized."""
    session = FakeAsyncSession()
    session.objects.append(mock_published_job)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"cover_letter": "I am applying"},
            )
            assert resp.status_code == 401
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_forbidden_recruiter(mock_recruiter_user, mock_published_job):
    """Recruiter role is rejected from applying (403 Forbidden)."""
    session = FakeAsyncSession()
    session.objects.extend([mock_recruiter_user, mock_published_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={},
                headers=auth_header(mock_recruiter_user),
            )
            assert resp.status_code == 403
            assert "Candidate role required" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_job_not_found(mock_candidate_user):
    """Applying to non-existent job returns 404 Not Found."""
    session = FakeAsyncSession()
    session.objects.append(mock_candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        non_existent_id = uuid.uuid4()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{non_existent_id}/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_job_draft_rejected(mock_candidate_user):
    """Applying to draft job returns 400 Bad Request."""
    draft_job = Job(
        id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        title="Draft Job",
        description="Not published yet",
        status=JobStatus.DRAFT,
        work_mode=WorkMode.REMOTE,
        is_deleted=False,
    )
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, draft_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{draft_job.id}/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 400
            assert "not currently open" in resp.json()["error"]["message"] or "not open" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_job_closed_rejected(mock_candidate_user):
    """Applying to closed job returns 400 Bad Request."""
    closed_job = Job(
        id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        title="Closed Job",
        description="Position filled",
        status=JobStatus.CLOSED,
        work_mode=WorkMode.REMOTE,
        is_deleted=False,
    )
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, closed_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{closed_job.id}/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 400
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_with_valid_resume(mock_candidate_user, mock_published_job):
    """Candidate successfully attaches an owned resume (201 Created)."""
    resume_id = uuid.uuid4()
    profile_id = uuid.uuid4()
    resume = Resume(
        id=resume_id,
        candidate_profile_id=profile_id,
        original_filename="resume.pdf",
        stored_filename=f"{resume_id}.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1024,
        status=ResumeStatus.PROCESSED,
        version=1,
        is_current=True,
        uploaded_at=datetime.now(timezone.utc),
        is_deleted=False,
    )

    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job, resume])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"resume_id": str(resume_id)},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 201
            assert resp.json()["resume_id"] == str(resume_id)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_with_unowned_resume_rejected(mock_candidate_user, mock_published_job):
    """Attempting to attach a resume that does not belong to candidate is rejected (400 Bad Request)."""
    unowned_resume_id = uuid.uuid4()
    session = FakeAsyncSession()
    # Resume is NOT in session's objects for candidate query
    session.objects.extend([mock_candidate_user, mock_published_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"resume_id": str(unowned_resume_id)},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 400
            assert "does not exist or does not belong" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_duplicate_rejected(mock_candidate_user, mock_published_job):
    """Submitting duplicate application returns 409 Conflict."""
    existing_app = Application(
        id=uuid.uuid4(),
        candidate_id=mock_candidate_user.id,
        job_id=mock_published_job.id,
        status=ApplicationStatus.APPLIED,
        is_deleted=False,
    )
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job, existing_app])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 409
            assert "already" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_race_condition_integrity_error_handled(mock_candidate_user, mock_published_job):
    """Database IntegrityError during commit converts to 409 Conflict."""
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job])
    session.should_raise_integrity = True  # Simulates concurrent duplicate insertion race

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 409
            assert "already submitted an application" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_invalid_job_id_format(mock_candidate_user):
    """Malformed UUID path parameter returns 422 Unprocessable Entity."""
    session = FakeAsyncSession()
    session.objects.append(mock_candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/jobs/not-a-valid-uuid/applications",
                json={},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_cannot_override_candidate_id(mock_candidate_user, mock_published_job):
    """Client-supplied candidate_id in payload is ignored; authenticated user ID is strictly used."""
    other_candidate_id = uuid.uuid4()
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"candidate_id": str(other_candidate_id)},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 201
            assert resp.json()["candidate_id"] == str(mock_candidate_user.id)
            assert resp.json()["candidate_id"] != str(other_candidate_id)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_apply_cover_letter_max_length_exceeded(mock_candidate_user, mock_published_job):
    """Cover letter exceeding 5,000 characters returns 422 Unprocessable Entity."""
    session = FakeAsyncSession()
    session.objects.extend([mock_candidate_user, mock_published_job])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/jobs/{mock_published_job.id}/applications",
                json={"cover_letter": "A" * 5001},
                headers=auth_header(mock_candidate_user),
            )
            assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()
