"""Unit and integration tests for Recruiter Candidate Profile Data & Resume Access.

Tests:
- Candidate name, email, phone, headline, bio, location, skills, experience returned in recruiter response
- Graceful handling of missing profile fields (all nulls)
- Authorized recruiter previewing/downloading resume
- Recruiter from different company denied access (403)
- Candidate role denied recruiter resume endpoints (403)
- Resume belonging to another candidate denied (403/404)
- Missing/deleted resume handled safely (404)
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.application import Application
from app.models.user import User
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.candidate_experience import CandidateExperience
from app.models.resume import Resume
from app.models.job import Job
from app.models.enums import UserRole, ApplicationStatus, ResumeStatus
from app.schemas.application import ApplicationResponse, ApplicationPaginatedResponse
from app.api.v1.applications.router import (
    get_application_recruiter_detail_endpoint,
    preview_application_resume_endpoint,
    download_application_resume_endpoint,
)
from app.exceptions.auth import PermissionDeniedError


def create_mock_candidate_with_profile():
    cand_id = uuid.uuid4()
    prof_id = uuid.uuid4()

    candidate = User(
        id=cand_id,
        first_name="Jane",
        last_name="Doe",
        email="jane.doe@example.com",
        phone_number="+1234567890",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_deleted=False,
    )

    profile = CandidateProfile(
        id=prof_id,
        user_id=cand_id,
        phone_number="+1234567890",
        headline="Senior AI Engineer",
        bio="Passionate engineer building LLM applications.",
        location="San Francisco, CA",
        profile_picture_url="https://cdn.example.com/jane.jpg",
    )

    skill1 = CandidateSkill(
        id=uuid.uuid4(),
        candidate_profile_id=prof_id,
        skill_name="Python",
        normalized_skill_name="python",
    )
    skill2 = CandidateSkill(
        id=uuid.uuid4(),
        candidate_profile_id=prof_id,
        skill_name="FastAPI",
        normalized_skill_name="fastapi",
    )
    profile.skills = [skill1, skill2]

    exp1 = CandidateExperience(
        id=uuid.uuid4(),
        candidate_profile_id=prof_id,
        company="TechCorp",
        job_title="Lead Architect",
        start_date=datetime(2021, 1, 1).date(),
    )
    profile.experience = [exp1]

    candidate.candidate_profile = profile
    return candidate, profile


def test_application_response_from_orm_enriched_full():
    """ApplicationResponse.from_orm_enriched correctly extracts real candidate and profile details."""
    candidate, profile = create_mock_candidate_with_profile()
    resume_id = uuid.uuid4()
    resume = Resume(
        id=resume_id,
        candidate_profile_id=profile.id,
        original_filename="Jane_Doe_Resume_2026.pdf",
        stored_filename="jane_stored.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1048576,
        status=ResumeStatus.PROCESSED,
        bucket_name="talentai-resumes",
        object_key="resumes/jane_stored.pdf",
    )

    app_id = uuid.uuid4()
    job_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    application = Application(
        id=app_id,
        candidate_id=candidate.id,
        job_id=job_id,
        resume_id=resume.id,
        status=ApplicationStatus.APPLIED,
        cover_letter="I am very excited about this role.",
        applied_at=now,
        updated_at=now,
    )
    application.candidate = candidate
    application.resume = resume

    resp = ApplicationResponse.from_orm_enriched(application)

    assert resp.id == app_id
    assert resp.candidate_name == "Jane Doe"
    assert resp.candidate_email == "jane.doe@example.com"
    assert resp.candidate_phone == "+1234567890"
    assert resp.candidate_headline == "Senior AI Engineer"
    assert resp.candidate_bio == "Passionate engineer building LLM applications."
    assert resp.candidate_location == "San Francisco, CA"
    assert resp.candidate_skills == ["Python", "FastAPI"]
    assert "Lead Architect at TechCorp" in (resp.candidate_experience or "")
    assert resp.resume_filename == "Jane_Doe_Resume_2026.pdf"
    assert resp.resume_mime_type == "application/pdf"
    assert resp.resume_file_size_bytes == 1048576


def test_application_response_from_orm_enriched_missing_profile():
    """ApplicationResponse handles candidate without a profile gracefully (null values)."""
    cand_id = uuid.uuid4()
    candidate = User(
        id=cand_id,
        first_name="John",
        last_name="",
        email="john@example.com",
        phone_number=None,
        role=UserRole.CANDIDATE,
        is_active=True,
    )
    candidate.candidate_profile = None

    app_id = uuid.uuid4()
    job_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    application = Application(
        id=app_id,
        candidate_id=candidate.id,
        job_id=job_id,
        resume_id=None,
        status=ApplicationStatus.APPLIED,
        cover_letter=None,
        applied_at=now,
        updated_at=now,
    )
    application.candidate = candidate
    application.resume = None

    resp = ApplicationResponse.from_orm_enriched(application)

    assert resp.candidate_name == "John"
    assert resp.candidate_email == "john@example.com"
    assert resp.candidate_phone is None
    assert resp.candidate_headline is None
    assert resp.candidate_skills is None
    assert resp.candidate_experience is None
    assert resp.resume_filename is None


@pytest.mark.asyncio
async def test_get_application_recruiter_detail_authorized():
    """Authorized recruiter receives enriched candidate data for their company's job."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    candidate, profile = create_mock_candidate_with_profile()
    job = Job(id=uuid.uuid4(), company_id=company_id, title="Backend Engineer")

    app_id = uuid.uuid4()
    application = Application(
        id=app_id,
        candidate_id=candidate.id,
        job_id=job.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.candidate = candidate
    application.job = job
    application.resume = None

    mock_db = AsyncMock()

    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        result = await get_application_recruiter_detail_endpoint(
            application_id=app_id,
            db=mock_db,
            current_user=recruiter,
        )

    assert result.candidate_name == "Jane Doe"
    assert result.candidate_email == "jane.doe@example.com"


@pytest.mark.asyncio
async def test_get_application_recruiter_detail_cross_company_denied():
    """Recruiter cannot access application belonging to another company's job (403)."""
    company_a = uuid.uuid4()
    company_b = uuid.uuid4()

    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_a,
        is_active=True,
    )

    candidate, profile = create_mock_candidate_with_profile()
    job = Job(id=uuid.uuid4(), company_id=company_b, title="Other Company Job")

    app_id = uuid.uuid4()
    application = Application(
        id=app_id,
        candidate_id=candidate.id,
        job_id=job.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.candidate = candidate
    application.job = job

    mock_db = AsyncMock()

    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with pytest.raises(PermissionDeniedError) as exc:
            await get_application_recruiter_detail_endpoint(
                application_id=app_id,
                db=mock_db,
                current_user=recruiter,
            )
        assert "belongs to another company" in str(exc.value)


@pytest.mark.asyncio
async def test_preview_application_resume_cross_company_denied():
    """Recruiter cannot preview resume for another company's application (403)."""
    company_a = uuid.uuid4()
    company_b = uuid.uuid4()

    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_a,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_b, title="Other Job")
    application = Application(
        id=uuid.uuid4(),
        job_id=job.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job

    mock_db = AsyncMock()
    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with pytest.raises(HTTPException) as exc:
            await preview_application_resume_endpoint(
                application_id=application.id,
                db=mock_db,
                current_user=recruiter,
            )
        assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_preview_application_resume_missing_resume_404():
    """When application has no resume attached, preview returns 404."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_id, title="My Job")
    candidate, profile = create_mock_candidate_with_profile()

    application = Application(
        id=uuid.uuid4(),
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=None,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job
    application.candidate = candidate
    application.resume = None

    mock_db = AsyncMock()
    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with pytest.raises(HTTPException) as exc:
            await preview_application_resume_endpoint(
                application_id=application.id,
                db=mock_db,
                current_user=recruiter,
            )
        assert exc.value.status_code == 404
        assert "No resume attached" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_preview_application_resume_belongs_to_other_candidate_denied():
    """If resume candidate_profile_id does not match applicant candidate profile, denied (403)."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_id, title="My Job")
    candidate, profile = create_mock_candidate_with_profile()

    # Mismatched profile id
    foreign_profile_id = uuid.uuid4()
    resume = Resume(
        id=uuid.uuid4(),
        candidate_profile_id=foreign_profile_id,
        original_filename="foreign.pdf",
        stored_filename="foreign_stored.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1000,
        bucket_name="talentai-resumes",
        object_key="resumes/foreign_stored.pdf",
    )

    application = Application(
        id=uuid.uuid4(),
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job
    application.candidate = candidate
    application.resume = resume

    mock_db = AsyncMock()
    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with pytest.raises(HTTPException) as exc:
            await preview_application_resume_endpoint(
                application_id=application.id,
                db=mock_db,
                current_user=recruiter,
            )
        assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_preview_application_resume_authorized_success():
    """Authorized recruiter streams resume file for preview successfully."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_id, title="My Job")
    candidate, profile = create_mock_candidate_with_profile()

    resume = Resume(
        id=uuid.uuid4(),
        candidate_profile_id=profile.id,
        original_filename="Jane_Resume.pdf",
        stored_filename="jane_stored.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1024,
        bucket_name="talentai-resumes",
        object_key="resumes/jane_stored.pdf",
    )

    application = Application(
        id=uuid.uuid4(),
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job
    application.candidate = candidate
    application.resume = resume

    mock_db = AsyncMock()
    mock_storage = MagicMock()
    mock_storage.object_exists.return_value = True

    mock_stream = MagicMock()
    mock_stream.read.side_effect = [b"%PDF-1.4 test resume content", b""]
    mock_storage.get_object.return_value = mock_stream

    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with patch("app.services.storage.minio_service.MinioStorageService.__new__", return_value=mock_storage):
            response = await preview_application_resume_endpoint(
                application_id=application.id,
                db=mock_db,
                current_user=recruiter,
            )

    assert response.status_code == 200
    assert response.media_type == "application/pdf"
    assert "inline" in response.headers["Content-Disposition"]
    assert "Jane_Resume.pdf" in response.headers["Content-Disposition"]


@pytest.mark.asyncio
async def test_download_application_resume_authorized_success():
    """Authorized recruiter downloads resume file as attachment successfully."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_id, title="My Job")
    candidate, profile = create_mock_candidate_with_profile()

    resume = Resume(
        id=uuid.uuid4(),
        candidate_profile_id=profile.id,
        original_filename="Jane_Resume.pdf",
        stored_filename="jane_stored.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1024,
        bucket_name="talentai-resumes",
        object_key="resumes/jane_stored.pdf",
    )

    application = Application(
        id=uuid.uuid4(),
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job
    application.candidate = candidate
    application.resume = resume

    mock_db = AsyncMock()
    mock_storage = MagicMock()
    mock_storage.object_exists.return_value = True

    mock_stream = MagicMock()
    mock_stream.read.side_effect = [b"%PDF-1.4 test resume content", b""]
    mock_storage.get_object.return_value = mock_stream

    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with patch("app.services.storage.minio_service.MinioStorageService.__new__", return_value=mock_storage):
            response = await download_application_resume_endpoint(
                application_id=application.id,
                db=mock_db,
                current_user=recruiter,
            )

    assert response.status_code == 200
    assert response.media_type == "application/pdf"
    assert "attachment" in response.headers["Content-Disposition"]
    assert "Jane_Resume.pdf" in response.headers["Content-Disposition"]


@pytest.mark.asyncio
async def test_preview_application_resume_missing_object_in_storage_404():
    """When resume record exists in DB but object does not exist in MinIO, returns 404."""
    company_id = uuid.uuid4()
    recruiter = User(
        id=uuid.uuid4(),
        role=UserRole.RECRUITER,
        company_id=company_id,
        is_active=True,
    )

    job = Job(id=uuid.uuid4(), company_id=company_id, title="My Job")
    candidate, profile = create_mock_candidate_with_profile()

    resume = Resume(
        id=uuid.uuid4(),
        candidate_profile_id=profile.id,
        original_filename="Jane_Resume.pdf",
        stored_filename="jane_stored.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1024,
        bucket_name="talentai-resumes",
        object_key="resumes/missing.pdf",
    )

    application = Application(
        id=uuid.uuid4(),
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.APPLIED,
        applied_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    application.job = job
    application.candidate = candidate
    application.resume = resume

    mock_db = AsyncMock()
    mock_storage = MagicMock()
    mock_storage.object_exists.return_value = False

    with patch("app.repositories.application_repository.ApplicationRepository.get_by_id_with_candidate", return_value=application):
        with patch("app.services.storage.minio_service.MinioStorageService.__new__", return_value=mock_storage):
            with pytest.raises(HTTPException) as exc:
                await preview_application_resume_endpoint(
                    application_id=application.id,
                    db=mock_db,
                    current_user=recruiter,
                )
            assert exc.value.status_code == 404
            assert "Resume file not found in storage" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_recruiter_resume_endpoint_candidate_role_denied():
    """Candidate attempting to call recruiter resume endpoint without company_id is denied (403)."""
    candidate = User(
        id=uuid.uuid4(),
        role=UserRole.CANDIDATE,
        company_id=None,
        is_active=True,
    )

    mock_db = AsyncMock()

    with pytest.raises(HTTPException) as exc:
        await preview_application_resume_endpoint(
            application_id=uuid.uuid4(),
            db=mock_db,
            current_user=candidate,
        )
    assert exc.value.status_code == 403
    assert "not affiliated with any company" in str(exc.value.detail)


