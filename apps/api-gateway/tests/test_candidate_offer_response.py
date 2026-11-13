"""Tests for Candidate Offer Response Workflow.

Covers:
1. Candidate accepts own OFFER application (200 OK, candidate_offer_response='accepted', offer_response_at set, note set).
2. Candidate declines own OFFER application (200 OK, candidate_offer_response='declined', offer_response_at set).
3. Candidate cannot respond to non-OFFER application (409 Conflict).
4. Duplicate offer response rejected (409 Conflict).
5. Other candidate cannot respond to application (404 Not Found - IDOR prevention).
6. Recruiter cannot submit candidate offer response (403 Forbidden).
7. Application status remains OFFER after response (no automatic HIRED/REJECTED transition).
8. Status history audit record is created atomically.
9. Recruiter notification is generated.
10. Unauthenticated request is rejected (401 Unauthorized).
"""

import uuid
from datetime import datetime, timezone
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.enums import UserRole, ApplicationStatus, CandidateOfferResponse
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.models.application_status_history import ApplicationStatusHistory
from app.models.notification import Notification
from app.auth.jwt import create_access_token
from app.database.dependencies import get_db
from app.schemas.application import CandidateOfferResponseCreate


class MockOfferResponseSession:
    """Mock session supporting Application, History, User, Job, and Notification tracking."""

    def __init__(self, filter_candidate_id=None):
        self.objects = []
        self.committed = False
        self.rolled_back = False
        self.filter_candidate_id = filter_candidate_id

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
            apps = [
                o for o in self.objects
                if isinstance(o, Application) and not getattr(o, "is_deleted", False)
            ]
            if self.filter_candidate_id is not None:
                apps = [a for a in apps if a.candidate_id == self.filter_candidate_id]
            if "count" in stmt_str.lower():
                return MockResult(None, count=len(apps))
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


@pytest.fixture
def candidate_user():
    return User(
        id=uuid.uuid4(),
        email="candidate_offer@example.com",
        first_name="Candidate",
        last_name="John",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )


@pytest.fixture
def other_candidate_user():
    return User(
        id=uuid.uuid4(),
        email="other_offer@example.com",
        first_name="Candidate",
        last_name="Jane",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )


@pytest.fixture
def recruiter_user():
    return User(
        id=uuid.uuid4(),
        email="recruiter_offer@example.com",
        first_name="Recruiter",
        last_name="Alice",
        role=UserRole.RECRUITER,
        company_id=uuid.uuid4(),
        is_active=True,
        is_verified=True,
        is_deleted=False,
    )


@pytest.fixture
def job_posting(recruiter_user):
    return Job(
        id=uuid.uuid4(),
        title="Senior Software Engineer",
        company_id=recruiter_user.company_id,
        created_by=recruiter_user.id,
        is_deleted=False,
    )


@pytest.fixture
def offer_application(candidate_user, job_posting):
    app_entity = Application(
        id=uuid.uuid4(),
        candidate_id=candidate_user.id,
        job_id=job_posting.id,
        status=ApplicationStatus.OFFER,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        candidate_offer_response=None,
        offer_response_at=None,
        offer_response_note=None,
        is_deleted=False,
    )
    app_entity.job = job_posting
    app_entity.candidate = candidate_user
    return app_entity


@pytest.fixture
def candidate_token(candidate_user):
    return create_access_token(
        user_id=str(candidate_user.id),
        email=candidate_user.email,
        role=candidate_user.role.value,
    )


@pytest.fixture
def other_candidate_token(other_candidate_user):
    return create_access_token(
        user_id=str(other_candidate_user.id),
        email=other_candidate_user.email,
        role=other_candidate_user.role.value,
    )


@pytest.fixture
def recruiter_token(recruiter_user):
    return create_access_token(
        user_id=str(recruiter_user.id),
        email=recruiter_user.email,
        role=recruiter_user.role.value,
    )


@pytest.mark.asyncio
async def test_candidate_accept_own_offer(candidate_user, offer_application, candidate_token):
    """1. Candidate accepts own OFFER application."""
    session = MockOfferResponseSession(filter_candidate_id=candidate_user.id)
    session.add(candidate_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={"response": "accepted", "note": "Excited to join the team!"},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "OFFER"  # Status preserved
    assert data["candidate_offer_response"] == "accepted"
    assert data["offer_response_note"] == "Excited to join the team!"
    assert data["offer_response_at"] is not None

    # Check history was recorded
    history_items = [o for o in session.objects if isinstance(o, ApplicationStatusHistory)]
    assert len(history_items) == 1
    assert history_items[0].actor_id == candidate_user.id
    assert "accepted the offer" in history_items[0].note

    # Check notification for recruiter
    notifs = [o for o in session.objects if isinstance(o, Notification)]
    assert len(notifs) == 1
    assert notifs[0].type == "Offer Response"


@pytest.mark.asyncio
async def test_candidate_decline_own_offer(candidate_user, offer_application, candidate_token):
    """2. Candidate declines own OFFER application."""
    session = MockOfferResponseSession(filter_candidate_id=candidate_user.id)
    session.add(candidate_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={"response": "declined", "note": "Accepted another offer."},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "OFFER"  # Status preserved
    assert data["candidate_offer_response"] == "declined"
    assert data["offer_response_note"] == "Accepted another offer."
    assert data["offer_response_at"] is not None


@pytest.mark.asyncio
async def test_candidate_cannot_respond_to_non_offer_status(candidate_user, offer_application, candidate_token):
    """3. Non-OFFER application cannot receive an offer response (409 Conflict)."""
    offer_application.status = ApplicationStatus.APPLIED
    session = MockOfferResponseSession(filter_candidate_id=candidate_user.id)
    session.add(candidate_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={"response": "accepted"},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 409
    body = resp.json()
    err_msg = body.get("detail") or body.get("error", {}).get("message") or ""
    assert "Offers can only be accepted or declined when application status is 'OFFER'" in err_msg


@pytest.mark.asyncio
async def test_duplicate_offer_response_rejected(candidate_user, offer_application, candidate_token):
    """4. Repeated offer response is rejected with 409 Conflict."""
    offer_application.candidate_offer_response = CandidateOfferResponse.ACCEPTED
    offer_application.offer_response_at = datetime.now(timezone.utc)
    session = MockOfferResponseSession(filter_candidate_id=candidate_user.id)
    session.add(candidate_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={"response": "declined"},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 409
    body = resp.json()
    err_msg = body.get("detail") or body.get("error", {}).get("message") or ""
    assert "already responded" in err_msg.lower()


@pytest.mark.asyncio
async def test_other_candidate_cannot_respond_idor(other_candidate_user, offer_application, other_candidate_token):
    """5. Candidate cannot respond to another candidate's application (404 IDOR prevention)."""
    # Session filter matches other_candidate_user, so offer_application (owned by candidate_user) won't be returned
    session = MockOfferResponseSession(filter_candidate_id=other_candidate_user.id)
    session.add(other_candidate_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {other_candidate_token}"},
            json={"response": "accepted"},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_recruiter_cannot_submit_candidate_offer_response(recruiter_user, offer_application, recruiter_token):
    """6. Recruiter is forbidden from calling the candidate offer response endpoint (403 Forbidden)."""
    session = MockOfferResponseSession()
    session.add(recruiter_user)
    session.add(offer_application)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            headers={"Authorization": f"Bearer {recruiter_token}"},
            json={"response": "accepted"},
        )

    app.dependency_overrides.clear()

    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_request_rejected(offer_application):
    """7. Unauthenticated request returns 401 Unauthorized."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/applications/{offer_application.id}/offer-response",
            json={"response": "accepted"},
        )

    assert resp.status_code == 401
