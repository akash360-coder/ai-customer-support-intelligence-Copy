from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.provider import AIAnalysisProvider, AIProviderError, OpenAIAnalysisProvider
from app.models.audit_log import AuditLog
from app.models.enums import AnalysisStatus
from app.models.ticket_analysis import TicketAnalysis
from app.models.user import User
from app.services.ticket_service import TicketService


class AIAnalysisService:
    def __init__(
        self,
        session: AsyncSession,
        provider: AIAnalysisProvider | None = None,
    ) -> None:
        self.session = session
        self.provider = provider or OpenAIAnalysisProvider()
        self.ticket_service = TicketService(session)

    async def analyze(self, ticket_id: UUID, actor: User) -> TicketAnalysis:
        ticket = await self.ticket_service.get(ticket_id, actor)
        settings_model = getattr(self.provider, "model", "openai")
        record = TicketAnalysis(
            ticket_id=ticket.id,
            provider="openai",
            model=settings_model,
            status=AnalysisStatus.PENDING,
        )
        self.session.add(record)
        await self.session.flush()
        self.session.add(
            AuditLog(
                ticket_id=ticket.id,
                actor_id=actor.id,
                entity_type="ticket",
                entity_id=ticket.id,
                action="AI_ANALYSIS_REQUESTED",
                previous_value=None,
                new_value=f"analysis_id={record.id}",
            )
        )

        try:
            result = await self.provider.analyze(
                subject=ticket.subject,
                description=ticket.description,
                customer_name=ticket.customer_name,
                category_hint=ticket.category,
            )
        except AIProviderError as exc:
            record.status = AnalysisStatus.FAILED
            record.error_message = str(exc)
            self.session.add(
                AuditLog(
                    ticket_id=ticket.id,
                    actor_id=actor.id,
                    entity_type="ticket",
                    entity_id=ticket.id,
                    action="AI_ANALYSIS_FAILED",
                    previous_value=None,
                    new_value=str(exc),
                )
            )
            await self.session.commit()
            await self.session.refresh(record)
            raise

        record.category = result.category
        record.priority = result.priority
        record.sentiment = result.sentiment
        record.summary = result.summary
        record.suggested_response = result.suggested_response
        record.key_information = result.key_information.model_dump()
        record.status = AnalysisStatus.COMPLETED
        record.error_message = None
        self.session.add(
            AuditLog(
                ticket_id=ticket.id,
                actor_id=actor.id,
                entity_type="ticket",
                entity_id=ticket.id,
                action="AI_ANALYSIS_COMPLETED",
                previous_value=None,
                new_value=f"analysis_id={record.id}",
            )
        )
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def latest(self, ticket_id: UUID, actor: User) -> TicketAnalysis | None:
        await self.ticket_service.get(ticket_id, actor)
        result = await self.session.execute(
            select(TicketAnalysis)
            .where(TicketAnalysis.ticket_id == ticket_id)
            .order_by(desc(TicketAnalysis.created_at), desc(TicketAnalysis.id))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def history(self, ticket_id: UUID, actor: User) -> list[TicketAnalysis]:
        await self.ticket_service.get(ticket_id, actor)
        result = await self.session.execute(
            select(TicketAnalysis)
            .where(TicketAnalysis.ticket_id == ticket_id)
            .order_by(desc(TicketAnalysis.created_at), desc(TicketAnalysis.id))
        )
        return list(result.scalars().all())
