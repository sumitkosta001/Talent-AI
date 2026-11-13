"""Application Entity Database Repository.

Provides data access routines for Application entity management using SQLAlchemy 2.0 Async ORM.
"""

import logging
from uuid import UUID
from datetime import datetime, timezone
from typing import Optional, List, Tuple, TYPE_CHECKING

from sqlalchemy import select, func, and_, desc
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.user import User
from app.models.candidate_profile import CandidateProfile
from app.exceptions.application import DuplicateApplicationError

if TYPE_CHECKING:
    from app.models.application_status_history import ApplicationStatusHistory

logger = logging.getLogger("talentai.repositories.application")



class ApplicationRepository:
    """Repository managing Application entity database operations."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize ApplicationRepository with active AsyncSession."""
        self.db = db

    async def create_application(
        self, application: Application, initial_history: bool = True
    ) -> Application:
        """Persist a new Application entity to the database and optionally record initial history.
        
        Catches database-level unique constraint violations on (candidate_id, job_id)
        and converts them to DuplicateApplicationError.
        """
        from app.models.application_status_history import ApplicationStatusHistory

        try:
            self.db.add(application)
            if hasattr(self.db, "flush"):
                await self.db.flush()

            if initial_history:
                history = ApplicationStatusHistory(
                    application_id=application.id,
                    actor_id=application.candidate_id,
                    previous_status=None,
                    new_status=application.status,
                    changed_at=application.applied_at or datetime.now(timezone.utc),
                    note="Initial application submission",
                )
                self.db.add(history)

            await self.db.commit()
            await self.db.refresh(application)
            return application


        except IntegrityError as exc:
            await self.db.rollback()
            err_msg = str(exc.orig) if hasattr(exc, "orig") else str(exc)
            # Check if this is the candidate_id / job_id unique constraint
            if "uq_applications_candidate_id_job_id" in err_msg or (
                "candidate_id" in err_msg and "job_id" in err_msg
            ):
                logger.warning(
                    "IntegrityError: Duplicate application detected for candidate %s and job %s",
                    application.candidate_id,
                    application.job_id,
                )
                raise DuplicateApplicationError("You have already submitted an application for this job posting.")
            raise
        except Exception:
            await self.db.rollback()
            raise

    async def get_by_id(
        self, application_id: UUID | str, for_update: bool = False
    ) -> Optional[Application]:
        """Fetch an active Application entity by UUID primary key.
        
        Args:
            application_id: Application UUID or string.
            for_update: If True, locks the row with SELECT FOR UPDATE to prevent race conditions.
        """
        if isinstance(application_id, str):
            application_id = UUID(application_id)

        stmt = select(Application).where(
            Application.id == application_id,
            Application.is_deleted == False,
        )
        if for_update:
            stmt = stmt.with_for_update()

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


    async def get_by_id_with_candidate(
        self, application_id: UUID | str
    ) -> Optional[Application]:
        """Fetch an active Application entity with candidate profile, resume, and skills eager loaded."""
        if isinstance(application_id, str):
            application_id = UUID(application_id)

        stmt = (
            select(Application)
            .where(
                Application.id == application_id,
                Application.is_deleted == False,
            )
            .options(
                selectinload(Application.candidate)
                .selectinload(User.candidate_profile)
                .selectinload(CandidateProfile.skills),
                selectinload(Application.candidate)
                .selectinload(User.candidate_profile)
                .selectinload(CandidateProfile.experience),
                selectinload(Application.resume),
                selectinload(Application.job),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_candidate_and_job(
        self, candidate_id: UUID | str, job_id: UUID | str
    ) -> Optional[Application]:
        """Fetch an active Application by candidate_id and job_id."""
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
        return result.scalar_one_or_none()



    async def get_by_candidate_and_id(
        self,
        candidate_id: UUID | str,
        application_id: UUID | str,
        for_update: bool = False,
    ) -> Optional[Application]:
        """Fetch an active Application belonging to the given candidate by its primary key.

        Returns None when not found, deleted, or owned by a different candidate,
        preventing IDOR by never distinguishing these cases.
        """
        if isinstance(candidate_id, str):
            candidate_id = UUID(candidate_id)
        if isinstance(application_id, str):
            application_id = UUID(application_id)

        stmt = select(Application).where(
            Application.id == application_id,
            Application.candidate_id == candidate_id,
            Application.is_deleted == False,
        )
        if for_update:
            stmt = stmt.with_for_update()

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


    async def save(self, application: Application) -> Application:
        """Persist an updated Application entity and refresh from the database."""
        try:
            self.db.add(application)
            await self.db.commit()
            await self.db.refresh(application)
            return application
        except Exception:
            await self.db.rollback()
            raise

    async def save_with_history(
        self, application: Application, history_item: "ApplicationStatusHistory"
    ) -> Tuple[Application, "ApplicationStatusHistory"]:
        """Persist application update and history entry in a single atomic transaction.

        Guarantees atomicity: if either the application update or the history insertion
        fails, the entire database transaction is rolled back. No orphan history records
        or unsynced status updates can occur.
        """
        try:
            self.db.add(application)
            self.db.add(history_item)
            await self.db.commit()
            await self.db.refresh(application)
            await self.db.refresh(history_item)
            return application, history_item
        except Exception:
            await self.db.rollback()
            raise

    async def get_history(
        self, application_id: UUID | str
    ) -> List["ApplicationStatusHistory"]:
        """Fetch all history records for an application ordered chronologically.

        Orders by changed_at ascending, using id as deterministic tie-breaker.
        """
        from app.models.application_status_history import ApplicationStatusHistory

        if isinstance(application_id, str):
            application_id = UUID(application_id)

        stmt = (
            select(ApplicationStatusHistory)
            .where(ApplicationStatusHistory.application_id == application_id)
            .order_by(
                ApplicationStatusHistory.changed_at.asc(),
                ApplicationStatusHistory.id.asc(),
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


    async def list_by_candidate(
        self,
        candidate_id: UUID | str,
        limit: int = 10,
        offset: int = 0,
    ) -> Tuple[List[Application], int]:
        """Return paginated active applications for a candidate, newest first.

        Supports limit/offset pagination.
        """
        if isinstance(candidate_id, str):
            candidate_id = UUID(candidate_id)

        base_filter = and_(
            Application.candidate_id == candidate_id,
            Application.is_deleted == False,
        )

        # Total count
        count_stmt = select(func.count()).select_from(Application).where(base_filter)
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar_one()

        # Paginated results sorted by applied_at DESC
        stmt = (
            select(Application)
            .where(base_filter)
            .order_by(desc(Application.applied_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), int(total)

    async def list_by_job(
        self,
        job_id: UUID | str,
        limit: int = 10,
        offset: int = 0,
        sort_by: str = "applied_at",
        sort_order: str = "desc",
        status: Optional[str] = None,
    ) -> Tuple[List[Application], int]:
        """Return paginated applications for a job with safe sorting and optional status filtering.

        Allowed sort_by fields: applied_at, updated_at, status.
        """
        if isinstance(job_id, str):
            job_id = UUID(job_id)

        conditions = [
            Application.job_id == job_id,
            Application.is_deleted == False,
        ]
        if status and status.strip():
            status_val = status.strip().lower()
            conditions.append(func.lower(Application.status) == status_val)

        base_filter = and_(*conditions)

        # Total count
        count_stmt = select(func.count()).select_from(Application).where(base_filter)
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar_one()

        # Determine sorting column
        sort_map = {
            "applied_at": Application.applied_at,
            "updated_at": Application.updated_at,
            "status": Application.status,
        }
        sort_column = sort_map.get(sort_by, Application.applied_at)
        order_func = desc if sort_order.lower() == "desc" else lambda x: x
        order_clause = order_func(sort_column)
        # Ensure deterministic tie-breaker
        stmt = (
            select(Application)
            .where(base_filter)
            .options(
                selectinload(Application.candidate)
                .selectinload(User.candidate_profile)
                .selectinload(CandidateProfile.skills),
                selectinload(Application.candidate)
                .selectinload(User.candidate_profile)
                .selectinload(CandidateProfile.experience),
                selectinload(Application.resume),
            )
            .order_by(order_clause, desc(Application.id))
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), int(total)
