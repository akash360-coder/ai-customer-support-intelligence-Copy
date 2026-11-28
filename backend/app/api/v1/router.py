from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.v1.teams import router as teams_router
from app.api.v1.tickets import router as tickets_router
from app.api.v1.users import router as users_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(tickets_router)
api_router.include_router(teams_router)
api_router.include_router(users_router)
