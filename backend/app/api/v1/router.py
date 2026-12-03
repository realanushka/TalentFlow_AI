"""Collects every v1 route module. Mounted at /api/v1 by main.py."""

from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    applications,
    audit,
    candidates,
    documents,
    feedback,
    interviews,
    invitations,
    jobs,
    matching,
    me,
    notifications,
    organizations,
)

api_router = APIRouter()
api_router.include_router(me.router)
api_router.include_router(organizations.router)
api_router.include_router(invitations.router)
api_router.include_router(jobs.router)
api_router.include_router(candidates.router)
api_router.include_router(documents.router)
api_router.include_router(applications.router)
api_router.include_router(notifications.router)
api_router.include_router(matching.router)
api_router.include_router(interviews.router)
api_router.include_router(analytics.router)
api_router.include_router(audit.router)
api_router.include_router(feedback.router)
