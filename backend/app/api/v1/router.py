"""Collects every v1 route module. Mounted at /api/v1 by main.py."""

from fastapi import APIRouter

from app.api.v1 import invitations, me, organizations

api_router = APIRouter()
api_router.include_router(me.router)
api_router.include_router(organizations.router)
api_router.include_router(invitations.router)
