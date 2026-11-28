import asyncio
import getpass
import re

from sqlalchemy import select

from app.core.security import hash_password, validate_password
from app.db.session import SessionLocal
from app.models.enums import UserRole
from app.models.user import User


async def create_admin(full_name: str, email: str, password: str) -> None:
    normalized_email = email.strip().lower()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized_email) is None:
        raise ValueError("Invalid email address")
    validate_password(password)

    async with SessionLocal() as session:
        existing = await session.execute(
            select(User).where(User.email == normalized_email)
        )
        if existing.scalar_one_or_none() is not None:
            raise ValueError("A user with this email already exists")

        user = User(
            full_name=full_name.strip(),
            email=normalized_email,
            role=UserRole.ADMIN,
            is_active=True,
            password_hash=hash_password(password),
        )
        session.add(user)
        await session.commit()


if __name__ == "__main__":
    name = input("Administrator full name: ").strip()
    email_address = input("Administrator email: ").strip()
    secret = getpass.getpass("Administrator password: ")
    confirmation = getpass.getpass("Confirm administrator password: ")
    if secret != confirmation:
        raise SystemExit("Passwords do not match")
    asyncio.run(create_admin(name, email_address, secret))
