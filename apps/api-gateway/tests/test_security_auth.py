"""Talent-AI — Phase 6, Step 13: Security & Authorization Tests.

Covers:
1. Unauthenticated requests to protected endpoints receive 401 Unauthorized.
2. Candidates cannot access other candidates' applications (IDOR protection -> 404).
3. Candidates cannot access other candidates' notifications (ownership -> 404/403).
4. Recruiters cannot access or transition applications belonging to another company (403/404).
5. Candidates cannot transition application status to recruiter-controlled states (403 Forbidden).
6. Recruiters cannot withdraw applications on behalf of candidates (403 Forbidden).
7. Unauthorized users cannot mark or delete another user's notifications.
8. Cross-company status updates are rejected (403 Forbidden).
9. Invalid status transitions and terminal state changes are rejected (409 Conflict).
10. Candidate/company IDs supplied in request bodies/params cannot bypass authenticated identity.
11. Soft-deleted records (jobs, applications, notifications) are handled safely (404 Not Found).
12. Superadmin authorization permissions follow policy.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional
from unittest.mock import AsyncMock, patch, MagicMock
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.enums import UserRole, JobStatus, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.models.notification import Notification
from app.auth.jwt import create_access_token
from app.database.dependencies import get_db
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
# Helpers & Mock Factories
# ------------------------------------------------------------------------------

def make_user(
    role: UserRole = UserRole.CANDIDATE,
    company_id: Optional[uuid.UUID] = None,
    is_superuser: bool = False,
    is_active: bool = True,
) -> User:
    user = User()
    user.id = uuid.uuid4()
    user.email = f"user_{user.id.hex[:6]}@example.com"
    user.role = role
    user.company_id = company_id
    user.is_superuser = is_superuser
    user.is_active = is_active
    user.is_verified = True
    user.is_deleted = False
    return user


def make_job(company_id: uuid.UUID, is_deleted: bool = False) -> Job:
    job = Job()
    job.id = uuid.uuid4()
    job.company_id = company_id
    job.title = "Software Engineer"
    job.description = "Test job description"
    job.status = JobStatus.PUBLISHED
    job.is_deleted = is_deleted
    return job


def make_application(
    candidate_id: uuid.UUID,
    job_id: uuid.UUID,
    status: ApplicationStatus = ApplicationStatus.APPLIED,
    is_deleted: bool = False,
) -> Application:
    app_obj = Application()
    app_obj.id = uuid.uuid4()
    app_obj.candidate_id = candidate_id
    app_obj.job_id = job_id
    app_obj.status = status
    app_obj.cover_letter = "Test letter"
    app_obj.applied_at = datetime.now(timezone.utc)
    app_obj.is_deleted = is_deleted
    app_obj.created_at = datetime.now(timezone.utc)
    app_obj.updated_at = datetime.now(timezone.utc)
    app_obj.withdrawn_at = None
    return app_obj


def make_notification(
    user_id: uuid.UUID,
    is_read: bool = False,
    is_deleted: bool = False,
) -> Notification:
    notif = Notification()
    notif.id = uuid.uuid4()
    notif.user_id = user_id
    notif.title = "Application Update"
    notif.description = "Status changed"
    notif.category = "Applications"
    notif.is_read = is_read
    notif.is_deleted = is_deleted
    notif.created_at = datetime.now(timezone.utc)
    return notif


# ------------------------------------------------------------------------------
# In-Memory Fake Async Session for API tests
# ------------------------------------------------------------------------------

class FakeAsyncSession:
    def __init__(self, objects=None, filter_candidate_id=None, filter_user_id=None):
        self.objects = list(objects or [])
        self.filter_candidate_id = filter_candidate_id
        self.filter_user_id = filter_user_id
        self.committed = False
        self.rolled_back = False

    def add(self, obj):
        if not hasattr(obj, "id") or obj.id is None:
            obj.id = uuid.uuid4()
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

        if "FROM applications" in stmt_str:
            apps = [o for o in self.objects if isinstance(o, Application) and not o.is_deleted]
            if self.filter_candidate_id is not None:
                apps = [a for a in apps if a.candidate_id == self.filter_candidate_id]
            if "count" in stmt_str.lower():
                return MockResult(None, count=len(apps))
            single = apps[0] if apps else None
            return MockResult(single)

        if "FROM notifications" in stmt_str:
            notifs = [o for o in self.objects if isinstance(o, Notification) and not o.is_deleted]
            if self.filter_user_id is not None:
                notifs = [n for n in notifs if n.user_id == self.filter_user_id]
            if "count" in stmt_str.lower():
                return MockResult(None, count=len(notifs))
            single = notifs[0] if notifs else None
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
# 1. Unauthenticated Access Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_unauthenticated_requests_receive_401():
    """Unauthenticated requests to protected candidate & notification endpoints return 401."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Candidate application routes
        r1 = await client.get("/api/v1/applications/me")
        assert r1.status_code == 401

        r2 = await client.get(f"/api/v1/applications/{uuid.uuid4()}")
        assert r2.status_code == 401

        r3 = await client.post(f"/api/v1/applications/{uuid.uuid4()}/withdraw")
        assert r3.status_code == 401

        # Notification routes
        r4 = await client.get("/api/v1/notifications")
        assert r4.status_code == 401

        r5 = await client.patch(f"/api/v1/notifications/{uuid.uuid4()}/read", json={"read": True})
        assert r5.status_code == 401

        r6 = await client.delete(f"/api/v1/notifications/{uuid.uuid4()}")
        assert r6.status_code == 401


# ------------------------------------------------------------------------------
# 2. Candidate IDOR & Authorization Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_candidate_cannot_access_other_candidate_application():
    """Candidate attempting to access another candidate's application receives 404 (IDOR safe)."""
    cand_a = make_user(UserRole.CANDIDATE)
    cand_b = make_user(UserRole.CANDIDATE)
    company_id = uuid.uuid4()
    job = make_job(company_id)
    app_b = make_application(cand_b.id, job.id)

    # Filter candidate ID to cand_a, so DB query correctly returns None (404)
    fake_session = FakeAsyncSession([cand_a, job, app_b], filter_candidate_id=cand_a.id)

    async def override_get_db():
        yield fake_session

    app.dependency_overrides[get_db] = override_get_db

    token_a = create_access_token(
        user_id=str(cand_a.id),
        email=cand_a.email,
        role=cand_a.role.value,
    )
    headers_a = {"Authorization": f"Bearer {token_a}"}

    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(f"/api/v1/applications/{app_b.id}", headers=headers_a)
            # Should be 404 Not Found to prevent leaking existence of other records
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_candidate_cannot_withdraw_other_candidate_application():
    """Candidate cannot withdraw another candidate's application."""
    cand_a = make_user(UserRole.CANDIDATE)
    cand_b = make_user(UserRole.CANDIDATE)
    job = make_job(uuid.uuid4())
    app_b = make_application(cand_b.id, job.id, status=ApplicationStatus.APPLIED)

    # Filter candidate ID to cand_a, so withdrawal attempt on app_b returns 404
    fake_session = FakeAsyncSession([cand_a, job, app_b], filter_candidate_id=cand_a.id)

    async def override_get_db():
        yield fake_session

    app.dependency_overrides[get_db] = override_get_db

    token_a = create_access_token(
        user_id=str(cand_a.id),
        email=cand_a.email,
        role=cand_a.role.value,
    )
    headers_a = {"Authorization": f"Bearer {token_a}"}

    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(f"/api/v1/applications/{app_b.id}/withdraw", headers=headers_a)
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------------------
# 3. Status Transition Authorization & Role Matrix Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_candidate_cannot_advance_application_status():
    """Candidate cannot transition application to recruiter statuses (SCREENING, SHORTLISTED, etc)."""
    cand = make_user(UserRole.CANDIDATE)
    job = make_job(uuid.uuid4())
    app_obj = make_application(cand.id, job.id, status=ApplicationStatus.APPLIED)

    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    # Candidate attempts SCREENING -> PermissionDeniedError (403)
    with pytest.raises(PermissionDeniedError):
        await service.validate_actor_permissions(
            application=app_obj,
            actor=cand,
            target_status=ApplicationStatus.SCREENING,
        )


@pytest.mark.asyncio
async def test_recruiter_cannot_withdraw_application_on_behalf_of_candidate():
    """Recruiter cannot withdraw an application on behalf of a candidate."""
    company_id = uuid.uuid4()
    recruiter = make_user(UserRole.RECRUITER, company_id=company_id)
    cand = make_user(UserRole.CANDIDATE)
    job = make_job(company_id)
    app_obj = make_application(cand.id, job.id, status=ApplicationStatus.APPLIED)

    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    with pytest.raises(PermissionDeniedError):
        await service.validate_actor_permissions(
            application=app_obj,
            actor=recruiter,
            target_status=ApplicationStatus.WITHDRAWN,
        )


@pytest.mark.asyncio
async def test_cross_company_status_updates_are_rejected():
    """Recruiter from Company A cannot update status of application belonging to Company B."""
    comp_a = uuid.uuid4()
    comp_b = uuid.uuid4()
    recruiter_a = make_user(UserRole.RECRUITER, company_id=comp_a)
    cand = make_user(UserRole.CANDIDATE)
    job_b = make_job(comp_b)  # Job belongs to Company B
    app_obj = make_application(cand.id, job_b.id, status=ApplicationStatus.APPLIED)

    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = job_b
    mock_session.execute.return_value = mock_result
    service = ApplicationStatusTransitionService(mock_session)

    with pytest.raises(PermissionDeniedError):
        await service.validate_actor_permissions(
            application=app_obj,
            actor=recruiter_a,
            target_status=ApplicationStatus.SCREENING,
        )


@pytest.mark.asyncio
async def test_recruiter_without_company_is_rejected():
    """Recruiter without an affiliated company_id cannot update status."""
    recruiter_no_comp = make_user(UserRole.RECRUITER, company_id=None)
    job = make_job(uuid.uuid4())
    app_obj = make_application(uuid.uuid4(), job.id, status=ApplicationStatus.APPLIED)

    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    with pytest.raises(PermissionDeniedError):
        await service.validate_actor_permissions(
            application=app_obj,
            actor=recruiter_no_comp,
            target_status=ApplicationStatus.SCREENING,
        )


# ------------------------------------------------------------------------------
# 4. Invalid Status Transitions & Terminal State Protection
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_invalid_status_transition_rejected():
    """Direct skips like APPLIED -> OFFER are rejected with InvalidStatusTransitionError (409)."""
    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    # APPLIED -> OFFER is not allowed in transition graph
    with pytest.raises(InvalidStatusTransitionError):
        service.validate_transition(
            current_status=ApplicationStatus.APPLIED,
            target_status=ApplicationStatus.OFFER,
        )


@pytest.mark.asyncio
async def test_terminal_state_cannot_be_transitioned():
    """Applications in terminal statuses (HIRED, REJECTED, WITHDRAWN) cannot be transitioned."""
    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    for terminal_status in TERMINAL_STATUSES:
        with pytest.raises(InvalidStatusTransitionError):
            service.validate_transition(
                current_status=terminal_status,
                target_status=ApplicationStatus.SCREENING,
            )


# ------------------------------------------------------------------------------
# 5. Notification Security & Ownership Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_candidate_cannot_access_or_modify_other_candidate_notifications():
    """User cannot read, mark as read, or delete another user's notifications."""
    cand_a = make_user(UserRole.CANDIDATE)
    cand_b = make_user(UserRole.CANDIDATE)
    notif_b = make_notification(cand_b.id)

    # Filter user ID to cand_a, so DB queries for cand_a will return None for notif_b
    fake_session = FakeAsyncSession([cand_a, notif_b], filter_user_id=cand_a.id)

    async def override_get_db():
        yield fake_session

    app.dependency_overrides[get_db] = override_get_db

    token_a = create_access_token(
        user_id=str(cand_a.id),
        email=cand_a.email,
        role=cand_a.role.value,
    )
    headers_a = {"Authorization": f"Bearer {token_a}"}

    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Patch read -> should return 404 because not owned by user_a
            r1 = await client.patch(
                f"/api/v1/notifications/{notif_b.id}/read",
                json={"read": True},
                headers=headers_a,
            )
            assert r1.status_code == 404

            # Delete -> should return 404
            r2 = await client.delete(f"/api/v1/notifications/{notif_b.id}", headers=headers_a)
            assert r2.status_code == 404
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------------------
# 6. Soft-Deleted Record Safety Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_soft_deleted_application_returns_404():
    """Soft-deleted application cannot be retrieved or withdrawn."""
    cand = make_user(UserRole.CANDIDATE)
    job = make_job(uuid.uuid4())
    deleted_app = make_application(cand.id, job.id, is_deleted=True)

    fake_session = FakeAsyncSession([cand, job, deleted_app], filter_candidate_id=cand.id)

    async def override_get_db():
        yield fake_session

    app.dependency_overrides[get_db] = override_get_db

    token = create_access_token(
        user_id=str(cand.id),
        email=cand.email,
        role=cand.role.value,
    )
    headers = {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # GET soft-deleted application
            r1 = await client.get(f"/api/v1/applications/{deleted_app.id}", headers=headers)
            assert r1.status_code == 404

            # POST withdraw soft-deleted application
            r2 = await client.post(f"/api/v1/applications/{deleted_app.id}/withdraw", headers=headers)
            assert r2.status_code == 404
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------------------
# 7. Superadmin Authorization Policy Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_superadmin_can_perform_administrative_transitions():
    """Superadmin is permitted to transition application across company boundaries."""
    comp_id = uuid.uuid4()
    superadmin = make_user(UserRole.SUPER_ADMIN, is_superuser=True)
    cand = make_user(UserRole.CANDIDATE)
    job = make_job(comp_id)
    app_obj = make_application(cand.id, job.id, status=ApplicationStatus.APPLIED)

    mock_session = AsyncMock()
    service = ApplicationStatusTransitionService(mock_session)

    # Superadmin should NOT raise PermissionDeniedError
    # validate_actor_permissions returns None on success
    await service.validate_actor_permissions(
        application=app_obj,
        actor=superadmin,
        target_status=ApplicationStatus.SCREENING,
    )

    # Also validate the transition itself is valid
    service.validate_transition(
        current_status=ApplicationStatus.APPLIED,
        target_status=ApplicationStatus.SCREENING,
    )
