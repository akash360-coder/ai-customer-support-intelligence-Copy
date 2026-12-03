from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.ai_service import AIAnalysisService
from app.services.team_service import TeamService
from app.services.ticket_service import TicketService


async def get_ticket_service(
    session: AsyncSession = Depends(get_db),
) -> TicketService:
    return TicketService(session)


async def get_team_service(
    session: AsyncSession = Depends(get_db),
) -> TeamService:
    return TeamService(session)


async def get_ai_analysis_service(
    session: AsyncSession = Depends(get_db),
) -> AIAnalysisService:
    return AIAnalysisService(session)
