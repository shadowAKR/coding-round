from typing import Annotated

from fastapi import APIRouter, Cookie, Response

from app.api.deps import SESSION_COOKIE, CurrentUser, Db
from app.core.config import settings
from app.models import User
from app.repositories import user_repo
from app.schemas.auth import LoginIn, SignupIn, UserOut
from app.services import auth_service

router = APIRouter(prefix="/api", tags=["auth"])


def _signed_in(response: Response, user: User, token: str) -> UserOut:
    response.set_cookie(
        SESSION_COOKIE, token, max_age=settings.session_days * 86400,
        httponly=True, samesite="lax", secure=settings.cookie_secure, path="/",
    )
    return UserOut(id=user.id, name=user.name, email=user.email)


@router.post("/auth/signup", status_code=201)
async def signup(data: SignupIn, db: Db, response: Response) -> UserOut:
    return _signed_in(response, *await auth_service.signup(db, data))


@router.post("/auth/login")
async def login(data: LoginIn, db: Db, response: Response) -> UserOut:
    return _signed_in(response, *await auth_service.login(db, data))


@router.post("/auth/logout", status_code=204)
async def logout(
    db: Db, response: Response, token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None
) -> None:
    if token:
        await auth_service.logout(db, token)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/auth/me")
async def me(user: CurrentUser) -> UserOut:
    return UserOut(id=user.id, name=user.name, email=user.email)


@router.get("/users")
async def users(_: CurrentUser, db: Db) -> list[UserOut]:
    return [UserOut(id=u.id, name=u.name, email=u.email) for u in await user_repo.all_users(db)]
