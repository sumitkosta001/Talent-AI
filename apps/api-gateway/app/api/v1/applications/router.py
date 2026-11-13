"""Candidate Applications REST API Router -- Phase 6, Step 4.

Endpoints:
  GET  /api/v1/applications/me                      -- paginated list of own applications
  GET  /api/v1/applications/{application_id}        -- single application detail
  POST /api/v1/applications/{application_id}/withdraw -- self-withdrawal by candidate
"""

import logging
import urllib.parse
from uuid import UUID
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.auth.dependencies import get_current_candidate, get_current_active_user
from app.models.user import User
from app.models.job import Job
from app.models.enums import UserRole
from app.auth.dependencies import get_current_company
from app.exceptions.auth import PermissionDeniedError
from sqlalchemy import select
from app.schemas.application import (
    ApplicationResponse,
    ApplicationPaginatedResponse,
    ApplicationStatusUpdate,
    ApplicationStatusHistoryResponse,
    CandidateOfferResponseCreate,
)
from app.services.application_service import ApplicationService
from app.exceptions.application import (
    ApplicationNotFoundError,
    WithdrawNotAllowedError,
    InvalidStatusTransitionError,
    OfferResponseNotAllowedError,
    DuplicateOfferResponseError,
)
from app.exceptions.base import TalentAIException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/applications", tags=["Applications"])


# ==============================================================================
# GET /api/v1/applications/me
# ==============================================================================

@router.get(
    "/me",
    response_model=ApplicationPaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated candidate applications",
    description=(
        "Returns a paginated, newest-first list of all active job applications "
        "submitted by the authenticated candidate. The candidate identity is resolved "
        "from the JWT token -- never from query parameters."
    ),
    operation_id="list_my_applications",
)
async def list_my_applications_endpoint(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_candidate: Annotated[User, Depends(get_current_candidate)],
    page: int = Query(1, ge=1, description="Page number (1-indexed)."),
    size: int = Query(10, ge=1, le=100, description="Items per page (max 100)."),
) -> ApplicationPaginatedResponse:
    """Return all applications for the authenticated candidate, paginated and newest-first."""
    service = ApplicationService(db)
    return await service.list_applications(
        candidate_user=current_candidate,
        page=page,
        size=size,
    )


# ==============================================================================
# GET /api/v1/applications/{application_id}
# ==============================================================================

@router.get(
    "/{application_id}",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single application detail",
    description=(
        "Returns details for one application owned by the authenticated candidate. "
        "Returns 404 for non-existent, deleted, or non-owned applications to prevent "
        "IDOR information leakage."
    ),
    operation_id="get_application_detail",
)
async def get_application_detail_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_candidate: Annotated[User, Depends(get_current_candidate)],
) -> ApplicationResponse:
    """Fetch a single application record owned by the authenticated candidate."""
    service = ApplicationService(db)
    try:
        application = await service.get_application_detail(
            application_id=application_id,
            candidate_user=current_candidate,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=exc.message)
    return ApplicationResponse.model_validate(application)


# ==============================================================================
# POST /api/v1/applications/{application_id}/withdraw
# ==============================================================================

@router.post(
    "/{application_id}/withdraw",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Withdraw a job application",
    description=(
        "Allows the authenticated candidate to withdraw their own application. "
        "Withdrawal is permitted only when the application status is APPLIED or REVIEWED. "
        "Returns 409 Conflict for statuses that do not permit withdrawal "
        "(INTERVIEWED, REJECTED, ACCEPTED). "
        "Returns 404 for non-existent, deleted, or non-owned applications."
    ),
    operation_id="withdraw_application",
)
async def withdraw_application_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_candidate: Annotated[User, Depends(get_current_candidate)],
) -> ApplicationResponse:
    """Withdraw an application owned by the authenticated candidate."""
    service = ApplicationService(db)
    try:
        application = await service.withdraw_application(
            application_id=application_id,
            candidate_user=current_candidate,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=exc.message)
    except WithdrawNotAllowedError as exc:
        raise HTTPException(status_code=409, detail=exc.message)
    except TalentAIException as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return ApplicationResponse.model_validate(application)


# ==============================================================================
# POST /api/v1/applications/{application_id}/offer-response
# ==============================================================================

@router.post(
    "/{application_id}/offer-response",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Respond to a job offer (candidate)",
    description=(
        "Allows the authenticated candidate to accept or decline an offer on their "
        "own application. Only permitted when the application status is OFFER and no "
        "prior response has been recorded. The application status remains OFFER; the "
        "recruiter must manually transition the status."
    ),
    operation_id="respond_to_offer",
)
async def respond_to_offer_endpoint(
    application_id: UUID,
    payload: CandidateOfferResponseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_candidate: Annotated[User, Depends(get_current_candidate)],
) -> ApplicationResponse:
    """Accept or decline a job offer on the candidate's own application."""
    from datetime import datetime, timezone as tz
    from app.repositories.application_repository import ApplicationRepository
    from app.models.application_status_history import ApplicationStatusHistory
    from app.services.notification_service import NotificationService

    repo = ApplicationRepository(db)
    application = await repo.get_by_candidate_and_id(
        candidate_id=current_candidate.id,
        application_id=application_id,
        for_update=True,
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    # Must be in OFFER status
    status_val = application.status.value if hasattr(application.status, "value") else str(application.status)
    if status_val.lower() != "offer":
        raise HTTPException(
            status_code=409,
            detail=OfferResponseNotAllowedError(status=status_val).message,
        )

    # No duplicate responses
    if application.candidate_offer_response is not None:
        curr_resp = (
            application.candidate_offer_response.value
            if hasattr(application.candidate_offer_response, "value")
            else str(application.candidate_offer_response)
        )
        raise HTTPException(
            status_code=409,
            detail=DuplicateOfferResponseError(current_response=curr_resp).message,
        )

    # Record the response
    now = datetime.now(tz.utc)
    application.candidate_offer_response = payload.response
    application.offer_response_at = now
    application.offer_response_note = payload.note

    # Create an audit history entry (status stays OFFER)
    history = ApplicationStatusHistory(
        application_id=application.id,
        actor_id=current_candidate.id,
        previous_status=application.status,
        new_status=application.status,
        changed_at=now,
        note=f"Candidate {payload.response.value} the offer"
        + (f": {payload.note}" if payload.note else ""),
    )

    await repo.save_with_history(application, history)

    # Notify the recruiter (best-effort, don't fail the response)
    try:
        app_with_rel = await repo.get_by_id_with_candidate(application.id)
        if app_with_rel and app_with_rel.job:
            job = app_with_rel.job
            notif_service = NotificationService(db)
            recruiter_id = getattr(job, "created_by", None)
            if recruiter_id:
                job_title = getattr(job, "title", None) or getattr(job, "role", "the position")
                cand_name = current_candidate.full_name or current_candidate.email
                await notif_service.notify_recruiter_offer_response(
                    recruiter_user_id=recruiter_id,
                    application_id=application.id,
                    candidate_name=cand_name,
                    job_title=job_title,
                    response_decision=payload.response.value,
                )
    except Exception as notify_exc:
        logger.warning("Failed to notify recruiter of offer response: %s", notify_exc)

    return ApplicationResponse.model_validate(application)


# ---------------------------------------------------------------------------
# Recruiter endpoints (Step 7)
# ---------------------------------------------------------------------------



@router.patch(
    "/{application_id}/status",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Update application status (recruiter)",
    description=(
        "Allows authorized recruiters or hiring managers to transition an application to a new status. "
        "Enforces the state‑machine, role permissions, and records an audit entry."
    ),
    operation_id="update_application_status",
)
async def update_application_status_endpoint(
    application_id: UUID,
    payload: ApplicationStatusUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_company)],
) -> ApplicationResponse:
    from app.services.application_status_transition_service import ApplicationStatusTransitionService
    service = ApplicationStatusTransitionService(db)
    try:
        updated_app = await service.transition_status(
            application_id=application_id,
            target_status=payload.status,
            actor=current_user,
            note=payload.note,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except (InvalidStatusTransitionError, WithdrawNotAllowedError) as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except TalentAIException as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return ApplicationResponse.model_validate(updated_app)


@router.get(
    "/{application_id}/history",
    response_model=ApplicationStatusHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get application status history (recruiter / candidate)",
    description=(
        "Returns chronological status transition history for an application. "
        "Recruiters can view history for jobs belonging to their company. "
        "Candidates can view history for their own applications."
    ),
    operation_id="get_application_status_history",
)
async def get_application_status_history_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ApplicationStatusHistoryResponse:
    from app.services.application_status_transition_service import ApplicationStatusTransitionService
    from app.schemas.application import ApplicationStatusHistoryResponse, ApplicationStatusHistoryItem
    service = ApplicationStatusTransitionService(db)
    try:
        history_records = await service.get_application_history(
            application_id=application_id,
            actor=current_user,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except TalentAIException as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    return ApplicationStatusHistoryResponse(
        application_id=application_id,
        history=[ApplicationStatusHistoryItem.model_validate(h) for h in history_records],
    )


@router.get(
    "/{application_id}/recruiter-detail",
    response_model=ApplicationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get single application recruiter detail",
    description="Returns detailed application info with candidate profile and resume metadata for authorized recruiters.",
    operation_id="get_application_recruiter_detail",
)
async def get_application_recruiter_detail_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_company)],
) -> ApplicationResponse:
    if not current_user.company_id:
        raise PermissionDeniedError("Recruiter account is not affiliated with any company.")

    from app.repositories.application_repository import ApplicationRepository
    repo = ApplicationRepository(db)
    app = await repo.get_by_id_with_candidate(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if not app.job or app.job.company_id != current_user.company_id:
        raise PermissionDeniedError("Access denied. Application belongs to another company's job.")

    return ApplicationResponse.from_orm_enriched(app)


async def _stream_recruiter_application_resume(
    application_id: UUID,
    db: AsyncSession,
    current_user: User,
    as_attachment: bool = False,
):
    if not current_user.company_id:
        raise PermissionDeniedError("Recruiter account is not affiliated with any company.")

    from app.repositories.application_repository import ApplicationRepository
    repo = ApplicationRepository(db)
    app = await repo.get_by_id_with_candidate(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if not app.job or app.job.company_id != current_user.company_id:
        raise PermissionDeniedError("Access denied. Application belongs to another company's job.")

    if not app.resume:
        raise HTTPException(status_code=404, detail="No resume attached to this application")

    resume = app.resume

    # Verify resume belongs to the candidate associated with that application
    cand = app.candidate
    cand_profile = getattr(cand, "candidate_profile", None)
    if not cand_profile or resume.candidate_profile_id != cand_profile.id:
        raise PermissionDeniedError("Resume does not belong to the candidate for this application.")

    if not resume.bucket_name or not resume.object_key:
        raise HTTPException(status_code=404, detail="Resume storage reference missing")

    from app.services.storage.minio_service import MinioStorageService
    storage = MinioStorageService()

    if not storage.object_exists(resume.bucket_name, resume.object_key):
        raise HTTPException(status_code=404, detail="Resume file not found in storage")

    stream = storage.get_object(resume.bucket_name, resume.object_key)

    safe_filename = resume.original_filename.replace("\r", "").replace("\n", "").replace('"', "")
    encoded_filename = urllib.parse.quote(safe_filename)
    ascii_filename = safe_filename.encode("ascii", errors="ignore").decode("ascii")
    if not ascii_filename.strip() or ascii_filename.startswith("."):
        ext = resume.file_extension or ".pdf"
        ascii_filename = f"resume{ext}"

    disp_type = "attachment" if as_attachment else "inline"
    headers = {
        "Content-Disposition": f'{disp_type}; filename="{ascii_filename}"; filename*=UTF-8\'\'{encoded_filename}'
    }

    def file_generator():
        try:
            while chunk := stream.read(65536):
                yield chunk
        finally:
            stream.close()
            if hasattr(stream, "release_conn"):
                stream.release_conn()

    return StreamingResponse(
        file_generator(),
        media_type=resume.mime_type or "application/pdf",
        headers=headers,
    )


@router.get(
    "/{application_id}/resume/preview",
    status_code=status.HTTP_200_OK,
    summary="Preview application resume inline (recruiter)",
    description="Stream resume file for inline previewing by authorized recruiters whose company owns the job posting.",
    operation_id="preview_application_resume",
)
async def preview_application_resume_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_company)],
):
    try:
        return await _stream_recruiter_application_resume(
            application_id=application_id,
            db=db,
            current_user=current_user,
            as_attachment=False,
        )
    except HTTPException:
        raise
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except Exception as exc:
        logger.error("Error streaming application resume preview: %s", str(exc))
        raise HTTPException(status_code=500, detail="Failed to retrieve resume preview")


@router.get(
    "/{application_id}/resume/download",
    status_code=status.HTTP_200_OK,
    summary="Download application resume (recruiter)",
    description="Download resume file as attachment by authorized recruiters whose company owns the job posting.",
    operation_id="download_application_resume",
)
async def download_application_resume_endpoint(
    application_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_company)],
):
    try:
        return await _stream_recruiter_application_resume(
            application_id=application_id,
            db=db,
            current_user=current_user,
            as_attachment=True,
        )
    except HTTPException:
        raise
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except Exception as exc:
        logger.error("Error downloading application resume: %s", str(exc))
        raise HTTPException(status_code=500, detail="Failed to download resume")


