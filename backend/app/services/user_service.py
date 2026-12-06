from math import ceil
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, validate_password
from app.models.audit_log import AuditLog
from app.models.enums import TicketStatus, UserRole
from app.models.support_team import SupportTeam
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.exceptions import ConflictError, NotFoundError, ValidationError


class UserService:
    ACTIVE_TICKET_STATUSES = (
        TicketStatus.OPEN.value,
        TicketStatus.IN_PROGRESS.value,
        TicketStatus.WAITING_FOR_CUSTOMER.value,
    )

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _validate_team(self, team_id: UUID | None) -> None:
        if team_id is None:
            return
        team = await self.session.get(SupportTeam, team_id)
        if team is None:
            raise NotFoundError("Support team not found")
        if not team.is_active:
            raise ValidationError("Support team is inactive")

    async def list(self) -> list[User]:
        result = await self.session.execute(select(User).order_by(User.created_at.desc()))
        return list(result.scalars().all())

    async def list_paginated(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None,
        role: UserRole | None,
        is_active: bool | None,
    ) -> dict:
        filters = []
        if search and search.strip():
            escaped_search = search.strip().replace("\\", "\\\\")
            escaped_search = escaped_search.replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_search}%"
            filters.append(
                or_(
                    User.full_name.ilike(pattern, escape="\\"),
                    User.email.ilike(pattern, escape="\\"),
                )
            )
        if role is not None:
            filters.append(User.role == role)
        if is_active is not None:
            filters.append(User.is_active.is_(is_active))

        total = (
            await self.session.execute(
                select(func.count()).select_from(User).where(*filters)
            )
        ).scalar_one()
        result = await self.session.execute(
            select(User)
            .where(*filters)
            .order_by(User.created_at.desc(), User.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return {
            "items": list(result.scalars().all()),
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 0,
        }

    async def get(self, user_id: UUID) -> User:
        user = await self.session.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    async def create(self, data: UserCreate, actor: User) -> User:
        try:
            validate_password(data.password)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if data.role == UserRole.TEAM_LEAD and data.support_team_id is None:
            raise ValidationError("Team leads must belong to a support team")
        if (
            data.role not in {UserRole.SUPPORT_AGENT, UserRole.TEAM_LEAD}
            and data.support_team_id is not None
        ):
            raise ValidationError("Only support users can belong to a support team")
        await self._validate_team(data.support_team_id)

        normalized_email = str(data.email).strip().lower()
        existing = await self.session.execute(
            select(User).where(User.email == normalized_email)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError("A user with this email already exists")

        user = User(
            full_name=data.full_name.strip(),
            email=normalized_email,
            role=data.role,
            is_active=data.is_active,
            password_hash=hash_password(data.password),
            support_team_id=data.support_team_id,
        )
        self.session.add(user)
        await self.session.flush()
        self.session.add(
            AuditLog(
                actor_id=actor.id,
                action="USER_CREATED",
                entity_type="user",
                entity_id=user.id,
                previous_value=None,
                new_value=f"role={user.role}",
            )
        )
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(self, user_id: UUID, data: UserUpdate, actor: User) -> User:
        user = await self.get(user_id)
        changes = data.model_dump(exclude_unset=True)
        if "email" in changes:
            if changes["email"] is None:
                raise ValidationError("Email cannot be null")
            normalized_email = str(changes["email"]).strip().lower()
            existing = await self.session.execute(
                select(User.id).where(
                    func.lower(User.email) == normalized_email,
                    User.id != user_id,
                )
            )
            if existing.scalar_one_or_none() is not None:
                raise ConflictError("A user with this email already exists")
            changes["email"] = normalized_email
        new_role = changes.get("role", user.role)
        new_team_id = changes.get("support_team_id", user.support_team_id)
        new_is_active = changes.get("is_active", user.is_active)
        if new_role == UserRole.TEAM_LEAD and new_team_id is None:
            raise ValidationError("Team leads must belong to a support team")
        if (
            new_role not in {UserRole.SUPPORT_AGENT, UserRole.TEAM_LEAD}
            and new_team_id is not None
        ):
            raise ValidationError("Only support users can belong to a support team")
        if "support_team_id" in changes:
            await self._validate_team(new_team_id)

        active_assignment = select(Ticket.id).where(
            Ticket.assigned_user_id == user_id,
            Ticket.status.in_(self.ACTIVE_TICKET_STATUSES),
        )
        if (
            new_role not in {UserRole.SUPPORT_AGENT, UserRole.TEAM_LEAD}
            or not new_is_active
        ):
            result = await self.session.execute(active_assignment.limit(1))
            if result.scalar_one_or_none() is not None:
                raise ConflictError("Reassign active tickets before changing this user")
        if new_team_id != user.support_team_id:
            team_assignments = active_assignment.where(
                Ticket.assigned_team_id.is_not(None)
                if new_team_id is None
                else Ticket.assigned_team_id != new_team_id
            )
            result = await self.session.execute(team_assignments.limit(1))
            if result.scalar_one_or_none() is not None:
                raise ConflictError("Reassign active tickets before changing this user's team")

        if "role" in changes or "is_active" in changes:
            if user.id == actor.id:
                if "role" in changes and changes["role"] != UserRole.ADMIN:
                    raise ValidationError("Administrators cannot demote their own account")
                if "is_active" in changes and changes["is_active"] is False:
                    raise ValidationError("Administrators cannot deactivate their own account")

        if "role" in changes or "is_active" in changes:
            result = await self.session.execute(
                select(User).where(User.role == UserRole.ADMIN, User.is_active.is_(True))
            )
            admins = list(result.scalars().all())
            if (
                user.role == UserRole.ADMIN
                and user.is_active
                and len(admins) == 1
                and (
                    changes.get("role", user.role) != UserRole.ADMIN
                    or changes.get("is_active", user.is_active) is False
                )
            ):
                raise ValidationError("At least one active administrator must remain")

        for field, new_value in changes.items():
            old_value = getattr(user, field)
            old_text = str(old_value) if old_value is not None else None
            new_text = str(new_value) if new_value is not None else None
            if old_text == new_text:
                continue
            setattr(user, field, new_value)
            self.session.add(
                AuditLog(
                    actor_id=actor.id,
                    action="USER_UPDATED",
                    entity_type="user",
                    entity_id=user.id,
                    previous_value=f"{field}={old_text}",
                    new_value=f"{field}={new_text}",
                )
            )

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise ConflictError("User update conflicts with existing data") from exc
        await self.session.refresh(user)
        return user
