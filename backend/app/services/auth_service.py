import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.exceptions import Conflict, Forbidden, Unauthorized
from app.core.security import (
    DUMMY_HASH, hash_password, hash_token, new_token, same_secret, verify_password,
)
from app.models import User
from app.repositories import user_repo
from app.schemas.auth import LoginIn, SignupIn


async def _start_session(db: AsyncSession, user: User) -> str:
    token = new_token()
    expires = datetime.now(UTC) + timedelta(days=settings.session_days)
    await user_repo.add_session(db, hash_token(token), user.id, expires)
    return token


async def signup(db: AsyncSession, data: SignupIn) -> tuple[User, str]:
    # Without the code anyone could join, and only team members may read emails
    if not same_secret(data.team_code, settings.team_signup_code):
        raise Forbidden("The team code is not right. Ask a teammate for it.")
    user = User(
        name=data.name,
        email=data.email,
        password_hash=await asyncio.to_thread(hash_password, data.password),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise Conflict("An account with this email already exists. Sign in instead.") from None
    token = await _start_session(db, user)
    await db.commit()
    return user, token


async def login(db: AsyncSession, data: LoginIn) -> tuple[User, str]:
    user = await user_repo.by_email(db, data.email)
    stored = user.password_hash if user else DUMMY_HASH
    valid = await asyncio.to_thread(verify_password, data.password, stored)
    if user is None or not valid:
        raise Unauthorized("Email or password is wrong.")
    token = await _start_session(db, user)
    await db.commit()
    return user, token


async def logout(db: AsyncSession, token: str) -> None:
    await user_repo.delete_session(db, hash_token(token))
    await db.commit()


async def current_user(db: AsyncSession, token: str | None) -> User:
    user = await user_repo.by_token_hash(db, hash_token(token)) if token else None
    if user is None:
        raise Unauthorized("Please sign in.")
    return user
