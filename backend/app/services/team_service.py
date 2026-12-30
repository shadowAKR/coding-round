from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.exceptions import Conflict, Forbidden, Unauthorized
from app.core.security import hash_token, new_token
from app.models import Team
from app.repositories import team_repo


async def add_team(db: AsyncSession, name: str, code: str, intake_key: str | None = None) -> tuple[Team, str]:
    intake_key = intake_key or new_token()
    team = Team(name=name, code_hash=hash_token(code), intake_key_hash=hash_token(intake_key))
    db.add(team)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise Conflict("Another team already uses this name, code or intake key.") from None
    return team, intake_key


async def ensure_default_team(db: AsyncSession, name: str, code: str, intake_key: str) -> Team:
    """Safe to run at every start. A code or key changed in the settings takes effect."""
    team = await team_repo.by_name(db, name)
    if team is None:
        return (await add_team(db, name, code, intake_key))[0]
    team.code_hash, team.intake_key_hash = hash_token(code), hash_token(intake_key)
    db.add(team)
    await db.commit()
    return team


async def team_for_code(db: AsyncSession, code: str) -> Team:
    if team := await team_repo.by_code_hash(db, hash_token(code)):
        return team
    raise Forbidden("The team code is not right. Ask a teammate for it.")


async def team_for_intake_key(db: AsyncSession, key: str | None) -> Team:
    if key and (team := await team_repo.by_intake_key_hash(db, hash_token(key))):
        return team
    raise Unauthorized("A valid X-API-Key header is needed.")
