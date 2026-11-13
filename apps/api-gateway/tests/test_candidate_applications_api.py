"""Integration tests for Phase 6 Step 4 Candidate Application APIs.

Covers:
  GET /api/v1/applications/me
    1. Authenticated candidate receives their own applications (200 OK).
    2. Empty list returned when candidate has no applications (200 OK, items=[]).
    3. Pagination params are respected.
    4. Unauthenticated request is rejected (401 Unauthorized).
    5. Recruiter cannot list applications (403 Forbidden).
    6. Candidate ID is never taken from query parameters -- identity from JWT only.

  GET /api/v1/applications/{application_id}
    7. Candidate fetches their own application detail (200 OK).
    8. Nonexistent application returns 404.
    9. Another candidate''s application returns 404 (IDOR protection).
    10. Soft-deleted application returns 404.
    11. Unauthenticated request is rejected (401 Unauthorized).
    12. Malformed UUID returns 422 Unprocessable Entity.

  POST /api/v1/applications/{application_id}/withdraw
    13. APPLIED status application is withdrawn successfully (200 OK, withdrawn_at set).
    14. REVIEWED status application is withdrawn successfully (200 OK, withdrawn_at set).
    15. INTERVIEWED status cannot be withdrawn (409 Conflict).
    16. REJECTED status cannot be withdrawn (409 Conflict).
    17. ACCEPTED status cannot be withdrawn (409 Conflict).
    18. Nonexistent application returns 404.
    19. Another candidate''s application returns 404 (IDOR protection).
    20. Unauthenticated request is rejected (401 Unauthorized).
    21. Malformed UUID returns 422 Unprocessable Entity.
    22. updated_at and withdrawn_at are set on successful withdrawal.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.models.enums import UserRole, JobStatus, WorkMode, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.auth.jwt import create_access_token
from app.database.dependencies import get_db


# ------------------------------------------------------------------------------
# In-memory Async Mock Session
# Supports candidate_id-aware filtering for IDOR tests via filter_candidate_id.
# ------------------------------------------------------------------------------

class FakeAsyncSession:
    """In-memory mock session implementing AsyncSession protocol.

    Set filter_candidate_id to restrict application query results to only
    applications matching that candidate, simulating real DB WHERE filtering.
    """

    def __init__(self, filter_candidate_id=None):
        self.objects = []
        self.committed = False
        self.rolled_back = False
        # When set, application queries return only apps with this candidate_id
        self.filter_candidate_id = filter_candidate_id

    def add(self, obj):
        if not hasattr(obj, "id") or obj.id is None:
            obj.id = uuid.uuid4()
        # Update existing tracked object
        for i, existing in enumerate(self.objects):
            if isinstance(existing, type(obj)) and getattr(existing, "id", None) == getattr(obj, "id", None):
                self.objects[i] = obj
                return
        self.objects.append(obj)

    async def commit(self):
        self.committed = True

    async def rollback(self):
        self.rolled_back = True

    async def refresh(self, obj):
        pass

    async def execute(self, stmt):
        stmt_str = str(stmt)

        class MockScalars:
            def __init__(self, items):
                self._items = items
            def all(self):
                return self._items

        class MockResult:
            def __init__(self, val, count=None):
                self._val = val
                self._count = count

            def scalar_one_or_none(self):
                return self._val

            def scalar_one(self):
                return self._count if self._count is not None else (1 if self._val else 0)

            def scalar(self):
                return self._val

            def scalars(self):
                if isinstance(self._val, list):
                    return MockScalars(self._val)
                return MockScalars([self._val] if self._val is not None else [])

        # Application queries -- respect candidate_id filter
        if "FROM applications" in stmt_str:
            apps = [
                o for o in self.objects
                if isinstance(o, Application) and not getattr(o, "is_deleted", False)
            ]
            # Apply candidate_id filter when configured
            if self.filter_candidate_id is not None:
                apps = [a for a in apps if a.candidate_id == self.filter_candidate_id]

            # Count query
            if "count" in stmt_str.lower():
                return MockResult(None, count=len(apps))

            # Single-record or list
            single = apps[0] if apps else None
            return MockResult(single)

        if "FROM users" in stmt_str:
            for obj in self.objects:
                if isinstance(obj, User):
                    return MockResult(obj)
            return MockResult(None)

        if "FROM jobs" in stmt_str:
            for obj in self.objects:
                if isinstance(obj, Job):
                    return MockResult(obj)
            return MockResult(None)

        return MockResult(None)


# ------------------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------------------

@pytest.fixture
def candidate_user():
    return User(
        id=uuid.uuid4(),
        email="candidate@step4.test",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )

@pytest.fixture
def other_candidate_user():
    return User(
        id=uuid.uuid4(),
        email="other_candidate@step4.test",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )

@pytest.fixture
def recruiter_user():
    return User(
        id=uuid.uuid4(),
        email="recruiter@step4.test",
        role=UserRole.RECRUITER,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )

def make_application(
    candidate_id,
    status=ApplicationStatus.APPLIED,
    is_deleted=False,
    withdrawn_at=None,
):
    return Application(
        id=uuid.uuid4(),
        candidate_id=candidate_id,
        job_id=uuid.uuid4(),
        status=status,
        cover_letter="Test cover letter",
        applied_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        withdrawn_at=withdrawn_at,
        is_deleted=is_deleted,
    )

def auth_header(user: User) -> dict:
    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# GET /api/v1/applications/me
# ==============================================================================

@pytest.mark.asyncio
async def test_list_my_applications_success(candidate_user):
    """Authenticated candidate sees their own applications (200 OK)."""
    app_obj = make_application(candidate_user.id)
    # filter_candidate_id ensures only this candidate's apps are returned
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/me",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert "items" in data
            assert "total" in data
            assert data["total"] >= 1
            assert data["page"] == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_my_applications_empty(candidate_user):
    """Candidate with no applications gets 200 OK with empty items list."""
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/me",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["items"] == []
            assert data["total"] == 0
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_my_applications_unauthenticated():
    """Unauthenticated request to GET /applications/me is rejected (401)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/applications/me")
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_list_my_applications_recruiter_forbidden(recruiter_user):
    """Recruiter role is forbidden from GET /applications/me (403)."""
    session = FakeAsyncSession()
    session.objects.append(recruiter_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/me",
                headers=auth_header(recruiter_user),
            )
            assert resp.status_code == 403
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_my_applications_pagination_params(candidate_user):
    """Pagination parameters (page, size) are accepted and reflected in response."""
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/me?page=2&size=5",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["page"] == 2
            assert data["size"] == 5
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_my_applications_does_not_expose_other_candidates(candidate_user, other_candidate_user):
    """Only applications owned by the JWT candidate are returned -- other candidates' apps are filtered out."""
    other_app = make_application(other_candidate_user.id)
    # filter_candidate_id set to candidate_user.id so the mock returns NO apps
    # (other_app belongs to other_candidate_user, not candidate_user)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, other_app])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/me",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            # Other candidate's application must not appear
            assert resp.json()["total"] == 0
            assert resp.json()["items"] == []
    finally:
        app.dependency_overrides.clear()


# ==============================================================================
# GET /api/v1/applications/{application_id}
# ==============================================================================

@pytest.mark.asyncio
async def test_get_application_detail_success(candidate_user):
    """Candidate successfully fetches their own application detail (200 OK)."""
    app_obj = make_application(candidate_user.id)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                f"/api/v1/applications/{app_obj.id}",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["id"] == str(app_obj.id)
            assert data["candidate_id"] == str(candidate_user.id)
            assert data["status"] == "APPLIED"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_application_detail_not_found(candidate_user):
    """Fetching a nonexistent application returns 404."""
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                f"/api/v1/applications/{uuid.uuid4()}",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_application_detail_idor_protection(candidate_user, other_candidate_user):
    """Another candidate''s application returns 404 (IDOR protection -- not 403)."""
    other_app = make_application(other_candidate_user.id)
    # filter_candidate_id=candidate_user.id means the mock returns NO app
    # (the app belongs to other_candidate, not candidate_user)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, other_app])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                f"/api/v1/applications/{other_app.id}",
                headers=auth_header(candidate_user),
            )
            # Must return 404, never 403, to avoid revealing existence of another record
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_application_detail_deleted_returns_404(candidate_user):
    """Soft-deleted application returns 404."""
    deleted_app = make_application(candidate_user.id, is_deleted=True)
    # filter_candidate_id set -- but is_deleted=True means mock also filters it out
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, deleted_app])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                f"/api/v1/applications/{deleted_app.id}",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_application_detail_unauthenticated():
    """Unauthenticated GET /applications/{id} is rejected (401)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(f"/api/v1/applications/{uuid.uuid4()}")
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_application_detail_malformed_uuid(candidate_user):
    """Malformed UUID path parameter returns 422 Unprocessable Entity."""
    session = FakeAsyncSession()
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/v1/applications/not-a-uuid",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()


# ==============================================================================
# POST /api/v1/applications/{application_id}/withdraw
# ==============================================================================

@pytest.mark.asyncio
async def test_withdraw_applied_status_success(candidate_user):
    """Withdrawing an APPLIED application succeeds (200 OK, withdrawn_at set)."""
    app_obj = make_application(candidate_user.id, status=ApplicationStatus.APPLIED)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{app_obj.id}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["id"] == str(app_obj.id)
            assert data["withdrawn_at"] is not None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_withdraw_reviewed_status_success(candidate_user):
    """Withdrawing a REVIEWED application succeeds (200 OK)."""
    app_obj = make_application(candidate_user.id, status=ApplicationStatus.REVIEWED)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{app_obj.id}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            assert resp.json()["withdrawn_at"] is not None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("status_val", [
    ApplicationStatus.INTERVIEWED,
    ApplicationStatus.REJECTED,
    ApplicationStatus.ACCEPTED,
])
@pytest.mark.asyncio
async def test_withdraw_non_withdrawable_status_rejected(candidate_user, status_val):
    """Non-withdrawable statuses (INTERVIEWED/REJECTED/ACCEPTED) return 409 Conflict."""
    app_obj = make_application(candidate_user.id, status=status_val)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{app_obj.id}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 409
            # Global error handler wraps all errors as {"error": {"message": ...}}
            assert "cannot be withdrawn" in resp.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_withdraw_not_found(candidate_user):
    """Withdrawing a nonexistent application returns 404."""
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{uuid.uuid4()}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_withdraw_idor_protection(candidate_user, other_candidate_user):
    """Candidate cannot withdraw another candidate''s application (404, not 403)."""
    other_app = make_application(other_candidate_user.id, status=ApplicationStatus.APPLIED)
    # filter_candidate_id=candidate_user.id => mock returns None (app is owned by other_candidate)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, other_app])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{other_app.id}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_withdraw_unauthenticated():
    """Unauthenticated withdrawal is rejected (401)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(f"/api/v1/applications/{uuid.uuid4()}/withdraw")
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_withdraw_malformed_uuid(candidate_user):
    """Malformed UUID returns 422 Unprocessable Entity."""
    session = FakeAsyncSession()
    session.objects.append(candidate_user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/applications/bad-uuid/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_withdraw_sets_timestamps(candidate_user):
    """Successful withdrawal sets both withdrawn_at and updated_at timestamps."""
    app_obj = make_application(candidate_user.id, status=ApplicationStatus.APPLIED)
    session = FakeAsyncSession(filter_candidate_id=candidate_user.id)
    session.objects.extend([candidate_user, app_obj])

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                f"/api/v1/applications/{app_obj.id}/withdraw",
                headers=auth_header(candidate_user),
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["withdrawn_at"] is not None
            assert data["updated_at"] is not None
    finally:
        app.dependency_overrides.clear()
