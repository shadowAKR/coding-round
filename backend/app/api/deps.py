from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Cookie, Depends, Header
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.database import SessionFactory
from app.models import Team, User
from app.services import auth_service, team_service

SESSION_COOKIE = "team_inbox_session"


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as db:
        yield db


Db = Annotated[AsyncSession, Depends(get_db)]


async def get_user(db: Db, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None) -> User:
    return await auth_service.current_user(db, token)


CurrentUser = Annotated[User, Depends(get_user)]


async def get_intake_team(db: Db, x_api_key: Annotated[str | None, Header()] = None) -> Team:
    return await team_service.team_for_intake_key(db, x_api_key)


IntakeTeam = Annotated[Team, Depends(get_intake_team)]
