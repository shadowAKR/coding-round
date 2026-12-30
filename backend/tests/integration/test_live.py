"""Uses a real server, because live updates need a real WebSocket."""
import asyncio
import json
import socket
import time

import pytest
import pytest_asyncio
import uvicorn
import websockets

from app.core.database import SessionFactory
from app.main import app
from app.services import team_service


@pytest_asyncio.fixture
async def server():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
    serving = asyncio.create_task(running.serve())
    while not running.started:
        await asyncio.sleep(0.02)
    await asyncio.sleep(0.3)  # let the listener connect
    yield f"ws://127.0.0.1:{port}/api/ws"
    running.should_exit = True
    await serving


def _cookie(client) -> dict:
    return {"Cookie": "; ".join(f"{k}={v}" for k, v in client.cookies.items())}


async def _next_for(ws, task_id):
    while True:
        message = json.loads(await asyncio.wait_for(ws.recv(), 2))
        if message.get("id") == task_id:
            return


async def test_change_reaches_the_others_within_two_seconds(server, sign_up, send, make_email):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    async with websockets.connect(server, additional_headers=_cookie(ravi)) as ws:
        start = time.perf_counter()
        id = (await send(make_email("m1"))).json()["task_id"]
        await _next_for(ws, id)
        await asha.post(f"/api/tasks/{id}/take")
        await _next_for(ws, id)
        await asha.patch(f"/api/tasks/{id}", json={"version": 2, "status": "done"})
        await _next_for(ws, id)
        assert time.perf_counter() - start < 2


async def _refused(server, headers) -> bool:
    try:
        async with websockets.connect(server, additional_headers=headers):
            return False
    except websockets.InvalidStatus as error:
        return error.response.status_code == 403


async def test_strangers_and_other_sites_get_no_live_updates(server, sign_up):
    asha = await sign_up("Asha")
    assert await _refused(server, {})
    assert await _refused(server, {"Cookie": "team_inbox_session=guess"})
    assert await _refused(server, _cookie(asha) | {"Origin": "https://evil.example"})


async def test_another_team_is_not_told(server, sign_up, send, make_email):
    async with SessionFactory() as db:
        await team_service.add_team(db, "Support", "5678")
    sam = await sign_up("Sam", "5678")
    async with websockets.connect(server, additional_headers=_cookie(sam)) as ws:
        await send(make_email("m1"))
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(ws.recv(), 1)
