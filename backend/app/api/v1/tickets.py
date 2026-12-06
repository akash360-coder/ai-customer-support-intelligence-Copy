from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.ai.provider import AIProviderError
from app.api.auth import get_current_user
from app.api.dependencies import get_ai_analysis_service, get_ticket_service
from app.models.enums import TicketPriority, TicketStatus
from app.models.user import User
from app.schemas.ai import TicketAnalysisResponse
from app.schemas.audit import AuditLogResponse
from app.schemas.common import PaginatedResponse
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate
from app.services.ai_service import AIAnalysisService
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    data: TicketCreate,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    return await service.create(data, actor)


@router.get("", response_model=PaginatedResponse[TicketResponse])
async def list_tickets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    ticket_status: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = None,
    assigned_team_id: UUID | None = None,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> dict:
    return await service.list(
        page=page,
        page_size=page_size,
        search=search,
        status=ticket_status.value if ticket_status else None,
        priority=priority.value if priority else None,
        assigned_team_id=assigned_team_id,
        actor=actor,
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    return await service.get(ticket_id, actor)


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: UUID,
    data: TicketUpdate,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> TicketResponse:
    return await service.update(ticket_id, data, actor)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ticket(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> None:
    await service.delete(ticket_id, actor)


@router.get("/{ticket_id}/history", response_model=list[AuditLogResponse])
async def ticket_history(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: TicketService = Depends(get_ticket_service),
) -> list:
    return await service.history(ticket_id, actor)


@router.post(
    "/{ticket_id}/ai-analysis",
    response_model=TicketAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
)
async def analyze_ticket(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: AIAnalysisService = Depends(get_ai_analysis_service),
) -> TicketAnalysisResponse:
    try:
        return await service.analyze(ticket_id, actor)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get(
    "/{ticket_id}/ai-analysis/latest",
    response_model=TicketAnalysisResponse | None,
)
async def latest_ticket_analysis(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: AIAnalysisService = Depends(get_ai_analysis_service),
) -> TicketAnalysisResponse | None:
    return await service.latest(ticket_id, actor)


@router.get(
    "/{ticket_id}/ai-analysis/history",
    response_model=list[TicketAnalysisResponse],
)
async def ticket_analysis_history(
    ticket_id: UUID,
    actor: User = Depends(get_current_user),
    service: AIAnalysisService = Depends(get_ai_analysis_service),
) -> list:
    return await service.history(ticket_id, actor)
