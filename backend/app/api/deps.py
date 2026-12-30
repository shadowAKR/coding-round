from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Cookie, Depends, Header
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.database import SessionFactory
from app.core.exceptions import Unauthorized
from app.core.security import same_secret
from app.models import User
from app.services import auth_service

SESSION_COOKIE = "team_inbox_session"


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as db:
        yield db


Db = Annotated[AsyncSession, Depends(get_db)]


async def get_user(db: Db, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None) -> User:
    return await auth_service.current_user(db, token)


CurrentUser = Annotated[User, Depends(get_user)]


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    if x_api_key is None or not same_secret(x_api_key, settings.ingest_api_key):
        raise Unauthorized("A valid X-API-Key header is needed.")
