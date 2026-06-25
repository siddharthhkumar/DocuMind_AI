"""
API Router Aggregator
Combines all v1 route modules into a single router.
"""

from fastapi import APIRouter

from app.api import chat
from app.api.v1 import auth, documents, health, query, research

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(query.router)
api_router.include_router(chat.router)
api_router.include_router(research.router)
