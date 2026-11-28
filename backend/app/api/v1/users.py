from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import require_roles
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import UserResponse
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


@router.get("", response_model=list[UserResponse])
async def list_users(
    service: UserService = Depends(get_user_service),
) -> list:
    return await service.list()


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
