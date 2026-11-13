"""API v1 Master Router Aggregator.

Assembles all domain sub-routers under `/api/v1` prefix.
"""

from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.candidates.router import router as candidates_router
from app.api.v1.jobs.router import router as jobs_router
from app.api.v1.companies.router import router as companies_router
from app.api.v1.applications.router import router as applications_router
from app.api.v1.notifications.router import router as notifications_router

api_v1_router = APIRouter(prefix="/v1")

# Include Authentication Router
api_v1_router.include_router(auth_router)

# Include Candidate Profile Router
api_v1_router.include_router(candidates_router)

# Include Jobs Router
api_v1_router.include_router(jobs_router)

# Include Companies Router
api_v1_router.include_router(companies_router)

# Include Applications Router (Phase 6 Step 4)
api_v1_router.include_router(applications_router)

# Include Notifications Router (Phase 6 Step 12)
api_v1_router.include_router(notifications_router)



