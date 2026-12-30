from datetime import datetime

from sqlalchemy import delete, func
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import User, UserSession


async def by_email(db: AsyncSession, email: str) -> User | None:
    return (await db.exec(select(User).where(User.email == email))).first()


async def by_id(db: AsyncSession, user_id: int) -> User | None:
    return await db.get(User, user_id)


async def in_team(db: AsyncSession, team_id: int) -> list[User]:
    return list((await db.exec(select(User).where(User.team_id == team_id).order_by(User.name, col(User.id)))).all())


async def by_token_hash(db: AsyncSession, token_hash: str) -> User | None:
    query = (
        select(User)
        .join(UserSession, col(UserSession.user_id) == User.id)
        .where(UserSession.token_hash == token_hash, col(UserSession.expires_at) > func.now())
    )
    return (await db.exec(query)).first()


async def add_session(db: AsyncSession, token_hash: str, user_id: int, expires_at: datetime) -> None:
    await db.exec(delete(UserSession).where(col(UserSession.expires_at) < func.now()))
    db.add(UserSession(token_hash=token_hash, user_id=user_id, expires_at=expires_at))


async def delete_session(db: AsyncSession, token_hash: str) -> None:
    await db.exec(delete(UserSession).where(col(UserSession.token_hash) == token_hash))
