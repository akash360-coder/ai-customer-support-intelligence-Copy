from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TicketStatus
from app.models.support_team import SupportTeam
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.team import TeamCreate, TeamUpdate
from app.services.exceptions import ConflictError, NotFoundError


class TeamService:
    ACTIVE_TICKET_STATUSES = (
        TicketStatus.OPEN.value,
        TicketStatus.IN_PROGRESS.value,
        TicketStatus.WAITING_FOR_CUSTOMER.value,
    )

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self) -> list[SupportTeam]:
        result = await self.session.execute(
            select(SupportTeam).order_by(SupportTeam.name.asc())
        )
        return list(result.scalars().all())

    async def get(self, team_id: UUID) -> SupportTeam:
        team = await self.session.get(SupportTeam, team_id)
        if team is None:
            raise NotFoundError("Support team not found")
        return team

    async def create(self, data: TeamCreate) -> SupportTeam:
        normalized = data.name.strip()
        existing = await self.session.execute(
            select(SupportTeam.id).where(func.lower(SupportTeam.name) == normalized.lower())
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError("A support team with this name already exists")

        team = SupportTeam(
            name=normalized,
            description=data.description.strip() if data.description else None,
            is_active=data.is_active,
        )
        self.session.add(team)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError("A support team with this name already exists") from exc
        await self.session.refresh(team)
        return team

    async def update(self, team_id: UUID, data: TeamUpdate) -> SupportTeam:
        team = await self.get(team_id)
        changes = data.model_dump(exclude_unset=True)

        if "name" in changes:
            normalized = changes["name"].strip()
            existing = await self.session.execute(
                select(SupportTeam.id).where(
                    func.lower(SupportTeam.name) == normalized.lower(),
                    SupportTeam.id != team_id,
                )
            )
            if existing.scalar_one_or_none() is not None:
                raise ConflictError("A support team with this name already exists")
            changes["name"] = normalized

        if team.is_active and changes.get("is_active") is False:
            active_ticket = await self.session.execute(
                select(Ticket.id)
                .where(
                    Ticket.assigned_team_id == team_id,
                    Ticket.status.in_(self.ACTIVE_TICKET_STATUSES),
                )
                .limit(1)
            )
            if active_ticket.scalar_one_or_none() is not None:
                raise ConflictError(
                    "Reassign or resolve active tickets before deactivating this team"
                )

        for field, value in changes.items():
            setattr(team, field, value)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError("Team update conflicts with existing data") from exc
        await self.session.refresh(team)
        return team

    async def delete(self, team_id: UUID) -> None:
        team = await self.session.scalar(
            select(SupportTeam)
            .where(SupportTeam.id == team_id)
            .with_for_update()
        )
        if team is None:
            raise NotFoundError("Support team not found")

        ticket = await self.session.scalar(
            select(Ticket.id)
            .where(Ticket.assigned_team_id == team_id)
            .limit(1)
        )
        member = await self.session.scalar(
            select(User.id)
            .where(User.support_team_id == team_id)
            .limit(1)
        )
        if ticket is not None or member is not None:
            raise ConflictError(
                "Teams with ticket or user relationships cannot be deleted; deactivate instead"
            )

        await self.session.delete(team)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError(
                "Team has relationships and cannot be deleted; deactivate instead"
            ) from exc
