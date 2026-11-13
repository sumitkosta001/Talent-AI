"""Application Pydantic Validation & Serialization Schemas."""

from uuid import UUID
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator, field_serializer, model_validator

from app.models.enums import ApplicationStatus, CandidateOfferResponse


class CandidateOfferResponseCreate(BaseModel):
    """Payload schema for candidate responding to a job offer."""

    response: CandidateOfferResponse = Field(
        ...,
        description="Candidate offer decision: 'accepted' or 'declined'.",
    )
    note: Optional[str] = Field(
        None,
        max_length=1000,
        description="Optional personal note or reason for the offer response.",
    )

    @field_validator("response", mode="before")
    @classmethod
    def normalize_response(cls, v: Any) -> Any:
        if isinstance(v, str) and v.strip():
            val = v.strip().lower()
            if val in CandidateOfferResponse._value2member_map_:
                return CandidateOfferResponse(val)
        return v

    @field_validator("note", mode="before")
    @classmethod
    def normalize_note(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, str):
            trimmed = v.strip()
            return trimmed if trimmed else None
        return v


class ApplicationCreate(BaseModel):
    """Payload schema for submitting a new job application."""

    job_id: Optional[UUID] = Field(None, description="Optional target job posting UUID (defaults to URL path parameter).")
    resume_id: Optional[UUID] = Field(None, description="Optional attached resume document UUID.")
    cover_letter: Optional[str] = Field(
        None,
        max_length=5000,
        description="Optional candidate cover letter (max 5,000 characters).",
    )

    @field_validator("cover_letter", mode="before")
    @classmethod
    def normalize_cover_letter(cls, v: Optional[str]) -> Optional[str]:
        """Normalize cover letter by trimming whitespace; convert blank string to None."""
        if v is None:
            return None
        if isinstance(v, str):
            trimmed = v.strip()
            return trimmed if trimmed else None
        return v


class ApplicationStatusUpdate(BaseModel):
    """Payload schema for updating the status of an application."""

    status: ApplicationStatus = Field(
        ...,
        description="Target lifecycle status (applied, screening, shortlisted, interview, offer, hired, rejected, withdrawn).",
    )
    note: Optional[str] = Field(
        None,
        max_length=1000,
        description="Optional status change audit note explaining the transition.",
    )

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, v: Any) -> Any:
        """Normalize status string to match ApplicationStatus enum case-insensitively."""
        if isinstance(v, str) and v.strip():
            val = v.strip().lower()
            if val in ApplicationStatus._value2member_map_:
                return ApplicationStatus(val)
        return v




class ApplicationResponse(BaseModel):
    """Response serialization payload for job application details.
    
    Safe DTO that excludes internal audit columns (created_by, updated_by, is_deleted, deleted_at).
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="Unique application identifier.")
    candidate_id: UUID = Field(..., description="Candidate user identifier.")
    job_id: UUID = Field(..., description="Job posting identifier.")
    resume_id: Optional[UUID] = Field(None, description="Attached resume identifier.")
    status: ApplicationStatus = Field(default=ApplicationStatus.APPLIED, description="Application lifecycle status.")
    cover_letter: Optional[str] = Field(None, description="Candidate cover letter text.")
    applied_at: datetime = Field(..., description="UTC timestamp when application was submitted.")
    updated_at: datetime = Field(..., description="UTC timestamp when application was last modified.")
    withdrawn_at: Optional[datetime] = Field(None, description="UTC timestamp when application was withdrawn.")

    # Candidate offer response fields
    candidate_offer_response: Optional[str] = Field(None, description="Candidate offer response (accepted/declined).")
    offer_response_at: Optional[datetime] = Field(None, description="Timestamp of offer response.")
    offer_response_note: Optional[str] = Field(None, description="Candidate note with offer response.")

    # Candidate Profile & Identity fields (hydrated for recruiter views or null when unavailable)
    candidate_name: Optional[str] = Field(None, description="Candidate full name.")
    candidate_email: Optional[str] = Field(None, description="Candidate email address.")
    candidate_phone: Optional[str] = Field(None, description="Candidate contact phone number.")
    candidate_headline: Optional[str] = Field(None, description="Candidate professional headline.")
    candidate_bio: Optional[str] = Field(None, description="Candidate personal biography.")
    candidate_location: Optional[str] = Field(None, description="Candidate location.")
    candidate_avatar_url: Optional[str] = Field(None, description="Candidate avatar URL.")
    candidate_skills: Optional[List[str]] = Field(None, description="Candidate skills list.")
    candidate_experience: Optional[str] = Field(None, description="Candidate experience summary.")
    ats_score: Optional[int] = Field(None, description="Calculated ATS evaluation match score.")

    # Resume attachment metadata
    resume_filename: Optional[str] = Field(None, description="Original filename of the attached resume.")
    resume_mime_type: Optional[str] = Field(None, description="MIME type of the attached resume.")
    resume_file_size_bytes: Optional[int] = Field(None, description="Attached resume size in bytes.")

    @classmethod
    def from_orm_enriched(cls, app: Any) -> "ApplicationResponse":
        """Build ApplicationResponse hydrating real candidate, profile, and resume data."""
        cand_name = None
        cand_email = None
        cand_phone = None
        cand_headline = None
        cand_bio = None
        cand_location = None
        cand_avatar = None
        cand_skills = None
        cand_exp = None
        res_filename = None
        res_mime = None
        res_size = None

        cand = getattr(app, "candidate", None)
        if cand:
            cand_name = getattr(cand, "full_name", None) or None
            cand_email = getattr(cand, "email", None)
            cand_phone = getattr(cand, "phone_number", None)
            cand_avatar = getattr(cand, "profile_picture_url", None)

            prof = getattr(cand, "candidate_profile", None)
            if prof:
                if not cand_phone and getattr(prof, "phone_number", None):
                    cand_phone = prof.phone_number
                cand_headline = getattr(prof, "headline", None)
                cand_bio = getattr(prof, "bio", None)
                cand_location = getattr(prof, "location", None)
                if not cand_avatar and getattr(prof, "profile_picture_url", None):
                    cand_avatar = prof.profile_picture_url

                # Skills
                skills_rel = getattr(prof, "skills", None)
                if skills_rel:
                    cand_skills = [
                        s.skill_name for s in skills_rel if hasattr(s, "skill_name") and s.skill_name
                    ]

                # Experience summary
                exp_rel = getattr(prof, "experience", None)
                if exp_rel:
                    cand_exp = ", ".join(
                        f"{e.job_title} at {e.company}" for e in exp_rel if hasattr(e, "job_title") and hasattr(e, "company")
                    )

        resume = getattr(app, "resume", None)
        if resume:
            res_filename = getattr(resume, "original_filename", None)
            res_mime = getattr(resume, "mime_type", None)
            res_size = getattr(resume, "file_size_bytes", None)

        # Candidate offer response fields
        raw_offer_resp = getattr(app, "candidate_offer_response", None)
        offer_resp_str = None
        if raw_offer_resp is not None:
            offer_resp_str = raw_offer_resp.value if hasattr(raw_offer_resp, "value") else str(raw_offer_resp)
        offer_resp_at = getattr(app, "offer_response_at", None)
        offer_resp_note = getattr(app, "offer_response_note", None)

        return cls(
            id=app.id,
            candidate_id=app.candidate_id,
            job_id=app.job_id,
            resume_id=app.resume_id,
            status=app.status,
            cover_letter=app.cover_letter,
            applied_at=app.applied_at,
            updated_at=app.updated_at,
            withdrawn_at=app.withdrawn_at,
            candidate_offer_response=offer_resp_str,
            offer_response_at=offer_resp_at,
            offer_response_note=offer_resp_note,
            candidate_name=cand_name,
            candidate_email=cand_email,
            candidate_phone=cand_phone,
            candidate_headline=cand_headline,
            candidate_bio=cand_bio,
            candidate_location=cand_location,
            candidate_avatar_url=cand_avatar,
            candidate_skills=cand_skills,
            candidate_experience=cand_exp,
            resume_filename=res_filename,
            resume_mime_type=res_mime,
            resume_file_size_bytes=res_size,
        )

    @field_serializer("status", mode="plain")
    def serialize_status_uppercase(self, v: Any, _info: Any) -> str:
        """Serialize ApplicationStatus enum values as uppercase strings (consistent with JobResponse)."""
        if hasattr(v, "name"):
            return v.name
        if hasattr(v, "value"):
            return str(v.value).upper()
        return str(v).upper()

    @field_serializer("candidate_offer_response", mode="plain", check_fields=False)
    def serialize_candidate_offer_response(self, v: Any, _info: Any) -> Optional[str]:
        """Serialize CandidateOfferResponse enum or string."""
        if v is None:
            return None
        if hasattr(v, "value"):
            return str(v.value)
        return str(v)


class ApplicationPaginatedResponse(BaseModel):
    """Paginated container response payload for application listing."""

    items: List[ApplicationResponse] = Field(default_factory=list, description="Page of application records.")
    total: int = Field(..., ge=0, description="Total matching applications count.")
    page: int = Field(..., ge=1, description="Current page number.")
    size: int = Field(..., ge=1, description="Items per page.")
    total_pages: int = Field(..., ge=0, description="Total available pages.")


class ApplicationStatusHistoryItem(BaseModel):
    """Schema representing an application status transition entry."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    previous_status: Optional[ApplicationStatus] = Field(None, description="Previous status before transition.")
    new_status: Optional[ApplicationStatus] = Field(None, description="New status after transition.")
    # For backward compatibility with tests expecting 'status' field:
    status: Optional[ApplicationStatus] = Field(None, description="Target lifecycle status (alias to new_status).")
    changed_at: datetime = Field(..., description="UTC timestamp when the status change occurred.")
    changed_by: Optional[UUID] = Field(None, alias="actor_id", description="User UUID who performed the status transition.")
    note: Optional[str] = Field(None, max_length=1000, description="Optional note or comment regarding the status change.")

    @model_validator(mode="before")
    @classmethod
    def populate_status_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "status" in data and "new_status" not in data:
                data["new_status"] = data["status"]
            elif "new_status" in data and "status" not in data:
                data["status"] = data["new_status"]
            if "actor_id" in data and "changed_by" not in data:
                data["changed_by"] = data["actor_id"]
        elif hasattr(data, "new_status"):
            # ORM instance
            new_st = getattr(data, "new_status")
            actor = getattr(data, "actor_id", None)
            prev_st = getattr(data, "previous_status", None)
            ch_at = getattr(data, "changed_at")
            nt = getattr(data, "note", None)
            return {
                "previous_status": prev_st,
                "new_status": new_st,
                "status": new_st,
                "changed_at": ch_at,
                "changed_by": actor,
                "note": nt,
            }
        return data

    @field_serializer("status", "new_status", "previous_status", mode="plain", check_fields=False)
    def serialize_status_uppercase(self, v: Any, _info: Any) -> Optional[str]:
        if v is None:
            return None
        if hasattr(v, "name"):
            return v.name
        if hasattr(v, "value"):
            return str(v.value).upper()
        return str(v).upper()


class ApplicationStatusHistoryResponse(BaseModel):
    """Response container for application status history trail."""

    model_config = ConfigDict(from_attributes=True)

    application_id: UUID = Field(..., description="Application UUID.")
    history: List[ApplicationStatusHistoryItem] = Field(default_factory=list, description="Chronological history entries.")

