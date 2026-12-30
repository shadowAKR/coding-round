import logging

import asyncpg
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout

from app.core.exceptions import AppError

log = logging.getLogger("team_inbox")


async def _app_error(_: Request, error: AppError) -> JSONResponse:
    return JSONResponse(jsonable_encoder({"detail": error.message, **error.extra}), error.status)


async def _invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    # The rejected input is left out: it may be a password or text that is not valid Unicode
    problems = [
        {"field": ".".join(str(part) for part in e["loc"][1:]), "message": e["msg"].removeprefix("Value error, ")}
        for e in error.errors()
    ]
    # Our own messages are complete sentences; the built-in ones need the field's name
    detail = " ".join(
        p["message"] if e["type"] == "value_error" else f"{p['field']}: {p['message']}."
        for p, e in zip(problems, error.errors())
    )
    return JSONResponse({"detail": detail.encode("utf-8", "replace").decode(), "errors": problems}, 422)


async def _database_down(_: Request, error: Exception) -> JSONResponse:
    if isinstance(error, DBAPIError) and not (
        error.connection_invalidated or isinstance(error, (OperationalError, InterfaceError))
    ):
        raise error
    log.error("Database unavailable: %r", error)
    return JSONResponse(
        {"detail": "The database is not available. Please try again."}, 503, {"Retry-After": "2"}
    )


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(RequestValidationError, _invalid)
    for kind in (
        DBAPIError, PoolTimeout, OSError,
        asyncpg.PostgresConnectionError, asyncpg.CannotConnectNowError, asyncpg.InterfaceError,
    ):
        app.add_exception_handler(kind, _database_down)
