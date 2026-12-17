from fastapi import APIRouter
from app.api.v1.endpoints import (
    ai,
    applications,
    auth,
    health,
    jobs,
    matches,
    notifications,
    resumes,
    users,
)

api_router = APIRouter()

# Register endpoint routers
api_router.include_router(health.router, tags=["Health & System"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Security"])
api_router.include_router(users.router, prefix="/users", tags=["Users & Profiles"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["Resume Studio & Parsing"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["Job Radar & Ingestion"])
api_router.include_router(matches.router, prefix="/matches", tags=["AI Matching & Recommendations"])
api_router.include_router(ai.router, prefix="/ai", tags=["Multi-Agent AI Studio"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notification Center"])
api_router.include_router(applications.router, prefix="/applications", tags=["Application Tracker"])
