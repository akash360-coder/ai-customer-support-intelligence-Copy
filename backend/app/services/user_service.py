from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, validate_password
from app.models.audit_log import AuditLog
from app.models.enums import UserRole
from app.models.support_team import SupportTeam
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.exceptions import ConflictError, NotFoundError, ValidationError


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _validate_team(self, team_id: UUID | None) -> None:
        if team_id is None:
            return
        team = await self.session.get(SupportTeam, team_id)
        if team is None:
            raise NotFoundError("Support team not found")

    async def list(self) -> list[User]:
        result = await self.session.execute(select(User).order_by(User.created_at.desc()))
        return list(result.scalars().all())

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
        await self._validate_team(changes.get("support_team_id"))

        admin_count = None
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
            admin_count = len(admins)
            if (
                user.role == UserRole.ADMIN
                and user.is_active
                and admin_count == 1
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

        await self.session.commit()
        await self.session.refresh(user)
        return user
