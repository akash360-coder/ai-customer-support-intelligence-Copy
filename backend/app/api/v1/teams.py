from fastapi import APIRouter, Depends, status

from app.api.auth import get_current_user, require_roles
from app.api.dependencies import get_team_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.team import TeamCreate, TeamResponse
from app.services.team_service import TeamService

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("", response_model=list[TeamResponse])
async def list_teams(
    _actor: User = Depends(get_current_user),
    service: TeamService = Depends(get_team_service),
) -> list:
    return await service.list()


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    data: TeamCreate,
    _actor: User = Depends(require_roles(UserRole.ADMIN)),
    service: TeamService = Depends(get_team_service),
) -> TeamResponse:
    return await service.create(data)
