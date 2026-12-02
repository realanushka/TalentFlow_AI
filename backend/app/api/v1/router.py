"""Collects every v1 route module. Mounted at /api/v1 by main.py."""

from fastapi import APIRouter

from app.api.v1 import (
    applications,
    candidates,
    documents,
    invitations,
    jobs,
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
