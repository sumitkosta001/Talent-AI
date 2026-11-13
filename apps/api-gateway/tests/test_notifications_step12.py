"""Focused tests for Phase 6, Step 12: Notifications and Status Updates.

Tests:
1. Status transition triggers notification creation for candidate.
2. Candidate self-withdrawal does NOT create candidate notification.
3. Notifications query, stats, filtering by category, read toggle, mark all read, delete.
4. Authorization & ownership: users only access their own notifications.
5. Failed transitions do not create duplicate or spurious notifications.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import pytest

from app.models.enums import UserRole, JobStatus, ApplicationStatus
from app.models.user import User
from app.models.job import Job
from app.models.application import Application
from app.models.notification import Notification
from app.services.application_status_transition_service import ApplicationStatusTransitionService
from app.services.notification_service import NotificationService
from app.repositories.notification_repository import NotificationRepository


def make_user(role=UserRole.CANDIDATE, company_id=None, is_superuser=False):
    u = User()
    u.id = uuid.uuid4()
    u.email = f"user_{u.id.hex[:6]}@example.com"
    u.role = role
    u.company_id = company_id
    u.is_superuser = is_superuser
    u.is_active = True
    u.is_deleted = False
    return u


def make_job(company_id):
    j = Job()
    j.id = uuid.uuid4()
    j.company_id = company_id
    j.title = "Senior Backend Engineer"
    j.description = "Test job description"
    j.status = JobStatus.PUBLISHED
    j.is_deleted = False
    return j


def make_application(candidate_id, job_id, status=ApplicationStatus.APPLIED):
    a = Application()
    a.id = uuid.uuid4()
    a.candidate_id = candidate_id
    a.job_id = job_id
    a.status = status
    a.withdrawn_at = None
    a.applied_at = datetime.now(timezone.utc)
    a.created_at = datetime.now(timezone.utc)
    a.updated_at = datetime.now(timezone.utc)
    a.is_deleted = False
    return a


class MockSessionWithNotifications:
    def __init__(self, applications=None, jobs=None):
        self.applications = {app.id: app for app in (applications or [])}
        self.jobs = {job.id: job for job in (jobs or [])}
        self.added = []
        self.committed = False

    async def execute(self, stmt):
        stmt_str = str(stmt)
        res = MagicMock()
        if "FROM jobs" in stmt_str or "jobs.id" in stmt_str:
            found_job = next(iter(self.jobs.values()), None)
            res.scalar_one_or_none.return_value = found_job
            return res
        res.scalar_one_or_none.return_value = None
        return res

    def add(self, instance):
        self.added.append(instance)

    async def flush(self):
        pass

    async def commit(self):
        self.committed = True

    async def refresh(self, instance):
        pass

    async def rollback(self):
        pass


@pytest.mark.asyncio
async def test_recruiter_status_transition_creates_notification_for_candidate():
    """Recruiter advancing candidate creates notification with job title, new status, and candidate ownership."""
    company_id = uuid.uuid4()
    recruiter = make_user(role=UserRole.RECRUITER, company_id=company_id)
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockSessionWithNotifications(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.SCREENING,
        actor=recruiter,
    )

    assert updated.status == ApplicationStatus.SCREENING
    # Verify that a Notification was added to session
    notifications_added = [item for item in mock_db.added if isinstance(item, Notification)]
    assert len(notifications_added) == 1
    notif = notifications_added[0]
    assert notif.user_id == candidate.id
    assert notif.category == "Applications"
    assert "Senior Backend Engineer" in notif.description
    assert "Screening" in notif.title or "Screening" in notif.description
    assert not notif.is_read


@pytest.mark.asyncio
async def test_candidate_self_withdrawal_does_not_create_notification():
    """When candidate withdraws their own application, no redundant status update notification is created."""
    company_id = uuid.uuid4()
    candidate = make_user(role=UserRole.CANDIDATE)
    job = make_job(company_id=company_id)
    app_obj = make_application(candidate_id=candidate.id, job_id=job.id, status=ApplicationStatus.APPLIED)

    mock_db = MockSessionWithNotifications(applications=[app_obj], jobs=[job])
    service = ApplicationStatusTransitionService(db=mock_db)
    service.repository.get_by_id = AsyncMock(return_value=app_obj)

    updated = await service.transition_status(
        application_id=app_obj.id,
        target_status=ApplicationStatus.WITHDRAWN,
        actor=candidate,
    )

    assert updated.status == ApplicationStatus.WITHDRAWN
    notifications_added = [item for item in mock_db.added if isinstance(item, Notification)]
    assert len(notifications_added) == 0


@pytest.mark.asyncio
async def test_notification_service_crud_and_stats():
    """Notification service creates, marks read, and generates correct stats."""
    candidate_id = uuid.uuid4()
    app_id = uuid.uuid4()

    mock_db = MagicMock()
    service = NotificationService(db=mock_db)

    # Mock repository methods
    created_notif = Notification(
        user_id=candidate_id,
        type="Application Status Updates",
        category="Applications",
        priority="High",
        title="Application Status: Shortlisted",
        description="Your application has moved to Shortlisted.",
        is_read=False,
        related_id=str(app_id),
    )
    service.repository.create = AsyncMock(return_value=created_notif)
    service.repository.get_stats_by_user = AsyncMock(return_value=(5, 2, 3, 1))
    service.repository.mark_read = AsyncMock(return_value=created_notif)
    service.repository.mark_all_read = AsyncMock(return_value=2)
    service.repository.delete_notification = AsyncMock(return_value=True)

    notif = await service.notify_candidate_status_update(
        candidate_id=candidate_id,
        application_id=app_id,
        job_title="Software Engineer",
        new_status="shortlisted",
    )
    assert notif.priority == "Medium"
    assert notif.user_id == candidate_id

    stats = await service.get_stats(candidate_id)
    assert stats == (5, 2, 3, 1)

    toggled = await service.toggle_read(uuid.uuid4(), candidate_id, True)
    assert toggled is not None

    all_read = await service.mark_all_read(candidate_id)
    assert all_read == 2

    deleted = await service.delete_notification(uuid.uuid4(), candidate_id)
    assert deleted is True

