from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.support_team import SupportTeam
from app.schemas.team import TeamCreate
from app.services.exceptions import ConflictError


class TeamService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self) -> list[SupportTeam]:
        result = await self.session.execute(
            select(SupportTeam).order_by(SupportTeam.name.asc())
        )
        return list(result.scalars().all())

    async def create(self, data: TeamCreate) -> SupportTeam:
        normalized = data.name.strip()
        existing = await self.session.execute(
            select(SupportTeam).where(SupportTeam.name == normalized)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError("A support team with this name already exists")

        team = SupportTeam(
            name=normalized,
            description=data.description.strip() if data.description else None,
            is_active=data.is_active,
        )
        self.session.add(team)
        await self.session.commit()
        await self.session.refresh(team)
        return team
