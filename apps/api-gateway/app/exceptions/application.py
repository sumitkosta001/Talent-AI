"""Application Domain Custom Exceptions."""

from uuid import UUID
from typing import Union
from app.exceptions.base import TalentAIException


class ApplicationError(TalentAIException):
    """Base exception for application-related domain errors."""

    def __init__(self, message: str = "An application error occurred.", status_code: int = 400) -> None:
        super().__init__(message=message, status_code=status_code)


class ApplicationNotFoundError(ApplicationError):
    """Raised when target job application does not exist or has been soft-deleted."""

    def __init__(self, application_id: Union[str, UUID] = "") -> None:
        msg = f"Application '{application_id}' not found." if application_id else "Application not found."
        super().__init__(message=msg, status_code=404)


class DuplicateApplicationError(ApplicationError):
    """Raised when candidate has already applied to the specified job."""

    def __init__(self, message: str = "You have already applied to this job posting.") -> None:
        super().__init__(message=message, status_code=409)


class IneligibleCandidateError(ApplicationError):
    """Raised when user attempting to apply is not an eligible candidate."""

    def __init__(self, message: str = "Only candidate accounts are eligible to submit job applications.") -> None:
        super().__init__(message=message, status_code=403)


class InvalidResumeAttachmentError(ApplicationError):
    """Raised when attached resume does not exist, is deleted, or does not belong to the candidate."""

    def __init__(self, message: str = "The selected resume does not belong to your candidate account or does not exist.") -> None:
        super().__init__(message=message, status_code=400)


class JobNotOpenForApplicationError(ApplicationError):
    """Raised when attempting to apply to a job that is not published, is closed, or is deleted."""

    def __init__(self, message: str = "This job posting is not currently open for applications.") -> None:
        super().__init__(message=message, status_code=400)


class WithdrawNotAllowedError(ApplicationError):
    """Raised when a candidate attempts to withdraw an application whose current status does not permit withdrawal."""

    def __init__(self, status: str = "") -> None:
        detail = f"Applications with status '{status}' cannot be withdrawn." if status else "This application cannot be withdrawn."
        super().__init__(message=detail, status_code=409)


class InvalidStatusTransitionError(ApplicationError):
    """Raised when an application status transition is disallowed by the lifecycle transition rules."""

    def __init__(self, current_status: str, target_status: str, message: str = "") -> None:
        if not message:
            message = f"Cannot transition application from '{current_status}' to '{target_status}'."
        super().__init__(message=message, status_code=409)


class OfferResponseNotAllowedError(ApplicationError):
    """Raised when candidate attempts to respond to an offer that is not in OFFER status."""

    def __init__(self, status: str = "") -> None:
        detail = f"Offers can only be accepted or declined when application status is 'OFFER' (current status: '{status}')." if status else "This application does not currently have an active offer to respond to."
        super().__init__(message=detail, status_code=409)


class DuplicateOfferResponseError(ApplicationError):
    """Raised when candidate has already responded to the offer."""

    def __init__(self, current_response: str = "") -> None:
        detail = f"You have already responded to this offer ({current_response}). Repeated responses are not permitted." if current_response else "You have already responded to this offer."
        super().__init__(message=detail, status_code=409)


