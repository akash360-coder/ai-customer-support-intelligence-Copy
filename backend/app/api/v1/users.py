from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import require_roles
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.common import PaginatedResponse
from app.schemas.user import UserCreate, UserUpdate
from app.services.user_service import UserService

router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)


async def get_user_service(session: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(session)


@router.post("", response_model=UserResponse, status_code=201)
async def create_user(
    data: UserCreate,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    service: UserService = Depends(get_user_service),
) -> User:
    return await service.create(data, actor)


@router.get(
    "",
    response_model=list[UserResponse] | PaginatedResponse[UserResponse],
)
async def list_users(
    page: int | None = Query(default=None, ge=1),
    page_size: int | None = Query(default=None, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    role: UserRole | None = None,
    is_active: bool | None = None,
    service: UserService = Depends(get_user_service),
) -> list[User] | dict:
    if all(value is None for value in (page, page_size, search, role, is_active)):
        return await service.list()
    return await service.list_paginated(
        page=page or 1,
        page_size=page_size or 20,
        search=search,
        role=role,
        is_active=is_active,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    service: UserService = Depends(get_user_service),
) -> User:
    return await service.get(user_id)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    service: UserService = Depends(get_user_service),
) -> User:
    return await service.update(user_id, data, actor)
