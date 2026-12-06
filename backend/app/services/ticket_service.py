from __future__ import annotations

from math import ceil
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.enums import TicketPriority, TicketStatus, UserRole
from app.models.support_team import SupportTeam
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import TicketCreate, TicketUpdate
from app.services.exceptions import AuthorizationError, NotFoundError, ValidationError


class TicketService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_team(self, team_id: UUID) -> SupportTeam:
        team = await self.session.get(SupportTeam, team_id)
        if team is None:
            raise NotFoundError("Support team not found")
        if not team.is_active:
            raise ValidationError("Support team is inactive")
        return team

    async def _get_assigned_user(
        self,
        user_id: UUID | None,
        team_id: UUID | None,
    ) -> User | None:
        if user_id is None:
            return None

        user = await self.session.get(User, user_id)
        if user is None:
            raise NotFoundError("Assigned user not found")
        if not user.is_active:
            raise ValidationError("Assigned user is inactive")
        if user.role not in {UserRole.SUPPORT_AGENT, UserRole.TEAM_LEAD}:
            raise ValidationError("Assigned user must have a support role")
        if team_id is not None and user.support_team_id != team_id:
            raise ValidationError("Assigned user must belong to the assigned team")
        return user

    async def create(self, data: TicketCreate, actor: User) -> Ticket:
        if actor.role == UserRole.CUSTOMER:
            if (
                data.customer_email.strip().lower() != actor.email.strip().lower()
                or data.customer_name.strip().casefold() != actor.full_name.strip().casefold()
            ):
                raise AuthorizationError("Customers can only create tickets for themselves")
            if (
                data.status != TicketStatus.OPEN
                or data.priority != TicketPriority.MEDIUM
                or data.category is not None
                or data.assigned_team_id is not None
                or data.assigned_user_id is not None
            ):
                raise AuthorizationError("Customers cannot set internal ticket fields")
        elif actor.role == UserRole.SUPPORT_AGENT:
            if data.assigned_team_id is not None or data.assigned_user_id is not None:
                raise AuthorizationError("Support agents cannot assign tickets during creation")
        elif actor.role == UserRole.TEAM_LEAD:
            if (
                data.assigned_team_id is not None
                and data.assigned_team_id != actor.support_team_id
            ):
                raise AuthorizationError("Team leads can only assign tickets to their own team")
            if (
                (data.assigned_team_id is not None or data.assigned_user_id is not None)
                and actor.support_team_id is None
            ):
                raise AuthorizationError("Team lead must belong to a support team")

        if data.assigned_team_id is not None:
            await self._get_team(data.assigned_team_id)
        assigned_user = await self._get_assigned_user(
            data.assigned_user_id,
            data.assigned_team_id,
        )
        if (
            actor.role == UserRole.TEAM_LEAD
            and assigned_user is not None
            and assigned_user.support_team_id != actor.support_team_id
        ):
            raise AuthorizationError("Team leads can only assign users in their own team")

        ticket = Ticket(
            subject=data.subject.strip(),
            description=data.description.strip(),
            customer_name=data.customer_name.strip(),
            customer_email=data.customer_email.strip().lower(),
            status=data.status.value,
            priority=data.priority.value,
            category=data.category.strip() if data.category else None,
            assigned_team_id=data.assigned_team_id,
            assigned_user_id=data.assigned_user_id,
        )
        self.session.add(ticket)
        await self.session.flush()
        self.session.add(
            AuditLog(
                ticket_id=ticket.id,
                actor_id=actor.id,
                action="CREATED",
                previous_value=None,
                new_value=f"status={ticket.status}; priority={ticket.priority}",
            )
        )
        if ticket.assigned_team_id is not None or ticket.assigned_user_id is not None:
            self.session.add(
                AuditLog(
                    ticket_id=ticket.id,
                    actor_id=actor.id,
                    action="ASSIGNED",
                    previous_value=None,
                    new_value=(
                        f"team_id={ticket.assigned_team_id}; "
                        f"assigned_user_id={ticket.assigned_user_id}"
                    ),
                )
            )
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    def _can_view(self, ticket: Ticket, actor: User) -> bool:
        if actor.role == UserRole.ADMIN:
            return True
        if actor.role == UserRole.SUPPORT_AGENT:
            return ticket.assigned_user_id == actor.id
        if actor.role == UserRole.TEAM_LEAD:
            return ticket.assigned_team_id == actor.support_team_id
        if actor.role == UserRole.CUSTOMER:
            return ticket.customer_email.lower() == actor.email.lower()
        return False

    async def get(self, ticket_id: UUID, actor: User) -> Ticket:
        ticket = await self.session.get(Ticket, ticket_id)
        if ticket is None:
            raise NotFoundError("Ticket not found")
        if not self._can_view(ticket, actor):
            raise AuthorizationError("You cannot view this ticket")
        return ticket

    async def list(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None,
        status: str | None,
        priority: str | None,
        assigned_team_id: UUID | None,
        actor: User,
    ) -> dict:
        filters = []

        if actor.role == UserRole.SUPPORT_AGENT:
            filters.append(Ticket.assigned_user_id == actor.id)
        elif actor.role == UserRole.TEAM_LEAD:
            filters.append(Ticket.assigned_team_id == actor.support_team_id)
        elif actor.role == UserRole.CUSTOMER:
            filters.append(Ticket.customer_email == actor.email.lower())

        if status:
            filters.append(Ticket.status == status)
        if priority:
            filters.append(Ticket.priority == priority)
        if assigned_team_id:
            filters.append(Ticket.assigned_team_id == assigned_team_id)

        if search and search.strip():
            escaped_search = search.strip().replace("\\", "\\\\")
            escaped_search = escaped_search.replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_search}%"
            filters.append(
                or_(
                    Ticket.subject.ilike(pattern, escape="\\"),
                    Ticket.description.ilike(pattern, escape="\\"),
                    Ticket.customer_name.ilike(pattern, escape="\\"),
                    Ticket.customer_email.ilike(pattern, escape="\\"),
                )
            )

        query = select(Ticket).where(*filters)
        count_query = select(func.count()).select_from(Ticket).where(*filters)
        total = (await self.session.execute(count_query)).scalar_one()
        result = await self.session.execute(
            query.order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(result.scalars().all())
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def update(self, ticket_id: UUID, data: TicketUpdate, actor: User) -> Ticket:
        ticket = await self.get(ticket_id, actor)
        if actor.role not in {UserRole.ADMIN, UserRole.TEAM_LEAD, UserRole.SUPPORT_AGENT}:
            raise AuthorizationError("You cannot update tickets")
        if actor.role == UserRole.SUPPORT_AGENT and ticket.assigned_user_id != actor.id:
            raise AuthorizationError("Ticket is not assigned to you")
        if actor.role == UserRole.TEAM_LEAD and ticket.assigned_team_id != actor.support_team_id:
            raise AuthorizationError("Ticket is outside your team")
        changes = data.model_dump(exclude_unset=True)

        assignment_fields = {"assigned_team_id", "assigned_user_id"}.intersection(changes)
        if actor.role == UserRole.SUPPORT_AGENT and assignment_fields:
            raise AuthorizationError("Support agents cannot change ticket assignments")

        new_team_id = changes.get("assigned_team_id", ticket.assigned_team_id)
        new_user_id = changes.get("assigned_user_id", ticket.assigned_user_id)
        if actor.role == UserRole.TEAM_LEAD:
            if new_team_id is not None and new_team_id != actor.support_team_id:
                raise AuthorizationError("Team leads can only assign tickets to their own team")
            if assignment_fields and actor.support_team_id is None:
                raise AuthorizationError("Team lead must belong to a support team")

        if assignment_fields:
            if new_team_id is not None:
                await self._get_team(new_team_id)
            assigned_user = await self._get_assigned_user(new_user_id, new_team_id)
            if (
                actor.role == UserRole.TEAM_LEAD
                and assigned_user is not None
                and assigned_user.support_team_id != actor.support_team_id
            ):
                raise AuthorizationError("Team leads can only assign users in their own team")

        audit_entries: list[AuditLog] = []
        for field, new_value in changes.items():
            old_value = getattr(ticket, field)
            if isinstance(old_value, list):
                continue
            if field in {"status", "priority"}:
                old_text = old_value.value if hasattr(old_value, "value") else str(old_value)
                new_text = new_value.value if hasattr(new_value, "value") else str(new_value)
            else:
                old_text = str(old_value) if old_value is not None else None
                new_text = str(new_value) if new_value is not None else None

            if old_text == new_text:
                continue

            stored_value = (
                new_value.value
                if hasattr(new_value, "value")
                else new_value.strip()
                if isinstance(new_value, str) and field in {
                    "subject",
                    "description",
                    "customer_name",
                    "customer_email",
                    "category",
                }
                else new_value
            )
            setattr(ticket, field, stored_value)
            action = {
                "status": "STATUS_CHANGED",
                "assigned_team_id": "ASSIGNMENT_CHANGED",
                "assigned_user_id": "ASSIGNMENT_CHANGED",
            }.get(field, "UPDATED")
            audit_entries.append(
                AuditLog(
                    ticket_id=ticket.id,
                    actor_id=actor.id,
                    action=action,
                    previous_value=old_text,
                    new_value=new_text,
                )
            )

        self.session.add(ticket)
        self.session.add_all(audit_entries)
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    async def delete(self, ticket_id: UUID, actor: User) -> None:
        if actor.role != UserRole.ADMIN:
            raise AuthorizationError("Only administrators can delete tickets")
        ticket = await self.get(ticket_id, actor)
        self.session.add(
            AuditLog(
                ticket_id=ticket.id,
                actor_id=actor.id,
                entity_type="ticket",
                entity_id=ticket.id,
                action="DELETED",
                previous_value="ticket",
                new_value=None,
            )
        )
        await self.session.flush()
        await self.session.delete(ticket)
        await self.session.commit()

    async def history(self, ticket_id: UUID, actor: User) -> list[AuditLog]:
        ticket = await self.session.get(Ticket, ticket_id)
        if ticket is not None and not self._can_view(ticket, actor):
            raise AuthorizationError("You cannot view this ticket history")
        if ticket is None and actor.role != UserRole.ADMIN:
            raise NotFoundError("Ticket history not found")
        result = await self.session.execute(
            select(AuditLog)
            .where(AuditLog.ticket_id == ticket_id)
            .order_by(AuditLog.created_at.asc())
        )
        history = list(result.scalars().all())
        if ticket is None and not history:
            raise NotFoundError("Ticket history not found")
        return history
