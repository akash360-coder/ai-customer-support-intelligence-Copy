from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.api.auth import get_current_user, require_roles
from app.api.dependencies import get_team_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate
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


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: UUID,
    _actor: User = Depends(get_current_user),
    service: TeamService = Depends(get_team_service),
) -> TeamResponse:
    return await service.get(team_id)


@router.patch("/{team_id}", response_model=TeamResponse)
async def update_team(
    team_id: UUID,
    data: TeamUpdate,
    _actor: User = Depends(require_roles(UserRole.ADMIN)),
    service: TeamService = Depends(get_team_service),
) -> TeamResponse:
    return await service.update(team_id, data)


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(
    team_id: UUID,
    _actor: User = Depends(require_roles(UserRole.ADMIN)),
    service: TeamService = Depends(get_team_service),
) -> Response:
    await service.delete(team_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
