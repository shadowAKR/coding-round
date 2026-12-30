import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.deps import SESSION_COOKIE
from app.api.origin import same_origin
from app.core.database import SessionFactory
from app.core.exceptions import Unauthorized
from app.models import User
from app.services import auth_service
from app.services.live_service import hub

router = APIRouter()
RECHECK_SECONDS = 30
SIGNED_OUT = 4401


async def _signed_in(socket: WebSocket) -> User | None:
    # A short database session of its own: 20 open sockets must not hold 20 connections
    async with SessionFactory() as db:
        try:
            return await auth_service.current_user(db, socket.cookies.get(SESSION_COOKIE))
        except Unauthorized:
            return None


async def _send(socket: WebSocket, queue: asyncio.Queue[str]) -> None:
    while True:
        try:
            await socket.send_text(await asyncio.wait_for(queue.get(), RECHECK_SECONDS))
        except TimeoutError:
            if not await _signed_in(socket):
                await socket.close(SIGNED_OUT)
                return


async def _wait_until_closed(socket: WebSocket) -> None:
    while True:
        await socket.receive_text()


@router.websocket("/api/ws")
async def live(socket: WebSocket) -> None:
    user = await _signed_in(socket) if same_origin(socket.headers) else None
    if user is None:
        await socket.close(SIGNED_OUT)
        return
    await socket.accept()
    queue = hub.subscribe(user.team_id)
    tasks = [asyncio.create_task(_send(socket, queue)), asyncio.create_task(_wait_until_closed(socket))]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        hub.unsubscribe(queue)
        for task in tasks:
            task.cancel()
        for result in await asyncio.gather(*tasks, return_exceptions=True):
            if isinstance(result, Exception) and not isinstance(result, (WebSocketDisconnect, RuntimeError)):
                raise result
