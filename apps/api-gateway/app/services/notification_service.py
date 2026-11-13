"""In-App Notification Domain Service.

Coordinates creation and delivery of internal notifications across domains
(e.g., application status transitions, job alerts).
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository

logger = logging.getLogger("talentai.services.notification")


class NotificationService:
    """Service handling in-app notifications creation, retrieval, and status management."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repository = NotificationRepository(db)

    async def notify_candidate_status_update(
        self,
        candidate_id: UUID,
        application_id: UUID,
        job_title: str,
        new_status: str,
        company_name: Optional[str] = None,
    ) -> Notification:
        """Create an in-app notification when an application status changes."""
        status_display = new_status.replace("_", " ").title()
        comp_str = f" at {company_name}" if company_name else ""
        title = f"Application Status: {status_display}"
        description = f"Your application for {job_title}{comp_str} has been moved to {status_display}."

        # Map status to UI category and priority
        priority = "High" if new_status.lower() in ("offer", "hired", "interview") else "Medium"

        notif = Notification(
            user_id=candidate_id,
            type="Application Status Updates",
            category="Applications",
            priority=priority,
            title=title,
            description=description,
            is_read=False,
            related_id=str(application_id),
            related_route=f"/candidate/applications/{application_id}",
            extra_data={
                "application_id": str(application_id),
                "job_title": job_title,
                "status": new_status,
                "company_name": company_name,
            },
        )
        await self.repository.create(notif)
        logger.info(
            "Created status change notification for candidate %s (app %s, status %s)",
            candidate_id,
            application_id,
            new_status,
        )
        return notif

    async def notify_recruiter_offer_response(
        self,
        recruiter_user_id: UUID | str,
        application_id: UUID | str,
        candidate_name: str,
        job_title: str,
        response_decision: str,
    ) -> Notification:
        """Create an in-app notification for the recruiter when candidate accepts/declines offer."""
        decision_display = response_decision.title()
        title = f"Offer {decision_display}: {candidate_name}"
        description = f"{candidate_name} has {response_decision.lower()} the job offer for {job_title}."

        notif = Notification(
            user_id=recruiter_user_id,
            type="Offer Response",
            category="Offers",
            priority="High",
            title=title,
            description=description,
            is_read=False,
            related_id=str(application_id),
            related_route=f"/recruiter/applicants/{application_id}",
            extra_data={
                "application_id": str(application_id),
                "job_title": job_title,
                "candidate_name": candidate_name,
                "response": response_decision,
            },
        )
        await self.repository.create(notif)
        logger.info(
            "Created offer response notification for recruiter %s (app %s, decision %s)",
            recruiter_user_id,
            application_id,
            response_decision,
        )
        return notif

    async def get_user_notifications(
        self,
        user_id: UUID | str,
        category: Optional[str] = None,
        is_read: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Notification]:
        return await self.repository.list_by_user(
            user_id=user_id,
            limit=limit,
            offset=offset,
            category=category,
            is_read=is_read,
        )

    async def get_stats(self, user_id: UUID | str) -> Tuple[int, int, int, int]:
        return await self.repository.get_stats_by_user(user_id)

    async def toggle_read(
        self, notification_id: UUID | str, user_id: UUID | str, is_read: bool
    ) -> Optional[Notification]:
        return await self.repository.mark_read(notification_id, user_id, is_read)

    async def mark_all_read(self, user_id: UUID | str) -> int:
        return await self.repository.mark_all_read(user_id)

    async def delete_notification(self, notification_id: UUID | str, user_id: UUID | str) -> bool:
        return await self.repository.delete_notification(notification_id, user_id)

    async def clear_all(self, user_id: UUID | str) -> int:
        return await self.repository.clear_all(user_id)

