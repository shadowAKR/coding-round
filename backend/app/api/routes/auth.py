from typing import Annotated

from fastapi import APIRouter, Cookie, Response

from app.api.deps import SESSION_COOKIE, CurrentUser, Db
from app.core.config import settings
from app.models import User
from app.repositories import team_repo, user_repo
from app.schemas.auth import LoginIn, SignupIn, UserOut
from app.services import auth_service

router = APIRouter(prefix="/api", tags=["auth"])


async def _out(db: Db, user: User) -> UserOut:
    team = await team_repo.by_id(db, user.team_id)
    return UserOut(id=user.id, name=user.name, email=user.email, team=team.name, timezone=settings.team_timezone)


async def _signed_in(db: Db, response: Response, user: User, token: str) -> UserOut:
    response.set_cookie(
        SESSION_COOKIE, token, max_age=settings.session_days * 86400,
        httponly=True, samesite="lax", secure=settings.cookie_secure, path="/",
    )
    return await _out(db, user)


@router.post("/auth/signup", status_code=201)
async def signup(data: SignupIn, db: Db, response: Response) -> UserOut:
    return await _signed_in(db, response, *await auth_service.signup(db, data))


@router.post("/auth/login")
async def login(data: LoginIn, db: Db, response: Response) -> UserOut:
    return await _signed_in(db, response, *await auth_service.login(db, data))


@router.post("/auth/logout", status_code=204)
async def logout(
    db: Db, response: Response, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None
) -> None:
    if token:
        await auth_service.logout(db, token)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/auth/me")
async def me(user: CurrentUser, db: Db) -> UserOut:
    return await _out(db, user)


@router.get("/users")
async def users(user: CurrentUser, db: Db) -> list[UserOut]:
    return [await _out(db, u) for u in await user_repo.in_team(db, user.team_id)]
