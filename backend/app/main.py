import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.errors import add_error_handlers
from app.api.frontend import serve_frontend
from app.api.origin import same_origin
from app.api.routes import auth, emails, notifications, tasks, time_logs, ws
from app.services.live_service import hub
from app.services.reminder_service import remind_forever
from app.services.warm_up import warm_up


@asynccontextmanager
async def lifespan(_: FastAPI):
    await warm_up()
    listener = asyncio.create_task(hub.listen_forever())
    reminders = asyncio.create_task(remind_forever())
    yield
    listener.cancel()
    reminders.cancel()


app = FastAPI(title="Team Inbox", lifespan=lifespan)
add_error_handlers(app)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS") and not same_origin(request.headers):
        return JSONResponse({"detail": "Requests from other sites are not allowed."}, 403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    elif request.url.path not in ("/docs", "/redoc"):
        # Third layer against code in emails: the page itself refuses inline scripts
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        )
    return response


for route in (auth, emails, notifications, tasks, time_logs, ws):
    app.include_router(route.router)
serve_frontend(app)  # last, because it answers every other address
