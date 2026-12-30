from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Team


async def by_id(db: AsyncSession, team_id: int) -> Team | None:
    return await db.get(Team, team_id)


async def by_name(db: AsyncSession, name: str) -> Team | None:
    return (await db.exec(select(Team).where(Team.name == name))).first()


async def by_code_hash(db: AsyncSession, code_hash: str) -> Team | None:
    return (await db.exec(select(Team).where(Team.code_hash == code_hash))).first()


async def by_intake_key_hash(db: AsyncSession, key_hash: str) -> Team | None:
    return (await db.exec(select(Team).where(Team.intake_key_hash == key_hash))).first()
