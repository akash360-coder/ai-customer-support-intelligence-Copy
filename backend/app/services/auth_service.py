from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    hash_password,
    validate_password,
    verify_password,
)
from app.models.audit_log import AuditLog
from app.models.enums import UserRole
from app.models.user import User
from app.services.exceptions import AuthenticationError, ConflictError, ValidationError


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def register(self, full_name: str, email: str, password: str) -> User:
        try:
            validate_password(password)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        normalized_email = email.strip().lower()
        existing = await self.session.execute(
            select(User).where(User.email == normalized_email)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError("A user with this email already exists")

        user = User(
            full_name=full_name.strip(),
            email=normalized_email,
            role=UserRole.CUSTOMER,
            is_active=True,
            password_hash=hash_password(password),
        )
        self.session.add(user)
        await self.session.flush()
        self.session.add(
            AuditLog(
                actor_id=user.id,
                action="USER_REGISTERED",
                entity_type="user",
                entity_id=user.id,
                previous_value=None,
                new_value="role=CUSTOMER",
            )
        )
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def login(self, email: str, password: str) -> str:
        result = await self.session.execute(
            select(User).where(User.email == email.strip().lower())
        )
        user = result.scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account is inactive")
        try:
            token = create_access_token(user.id, user.role)
        except RuntimeError as exc:
            raise ValidationError(str(exc)) from exc
        self.session.add(
            AuditLog(
                actor_id=user.id,
                action="USER_LOGIN",
                entity_type="user",
                entity_id=user.id,
                previous_value=None,
                new_value="successful",
            )
        )
        await self.session.commit()
        return token

    async def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        if not verify_password(current_password, user.password_hash):
            raise AuthenticationError("Current password is incorrect")
        try:
            validate_password(new_password)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        user.password_hash = hash_password(new_password)
        self.session.add(
            AuditLog(
                actor_id=user.id,
                action="PASSWORD_CHANGED",
                entity_type="user",
                entity_id=user.id,
                previous_value=None,
                new_value="password_hash=updated",
            )
        )
        await self.session.commit()
