"""Tests use their own database, built by the real migrations. App data is never touched."""
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import asyncpg
import pytest
import pytest_asyncio

BACKEND = Path(__file__).resolve().parents[1]

from dotenv import dotenv_values  # noqa: E402

_url = os.environ.get("DATABASE_URL") or dotenv_values(BACKEND.parent / ".env")["DATABASE_URL"]
_parts = urlsplit(_url)
# A suffix lets several groups of tests run side by side, each with its own database
TEST_DB = "team_inbox_test" + "".join(filter(str.isalnum, os.environ.get("TEST_DB_SUFFIX", "")))
os.environ["DATABASE_URL"] = urlunsplit(_parts._replace(path=f"/{TEST_DB}"))
os.environ["INGEST_API_KEY"] = "test-key"
os.environ["TEAM_SIGNUP_CODE"] = "test-code"

import httpx  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.database import SessionFactory, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _database():
    async def recreate(create: bool = True):
        admin = await asyncpg.connect(urlunsplit(_parts._replace(path="/postgres")))
        await admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        if create:
            await admin.execute(f"CREATE DATABASE {TEST_DB}")
        await admin.close()

    asyncio.run(recreate())
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=True)
    subprocess.run([sys.executable, "-m", "scripts.add_team", "--default"], cwd=BACKEND, check=True)
    yield
    asyncio.run(recreate(create=False))


@pytest_asyncio.fixture(autouse=True)
async def _clean():
    yield
    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE users, tasks RESTART IDENTITY CASCADE"))
        await connection.execute(text("DELETE FROM teams WHERE name <> 'Default team'"))
    await engine.dispose()


@pytest_asyncio.fixture
async def new_client():
    clients = []

    def make() -> httpx.AsyncClient:
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield make
    for client in clients:
        await client.aclose()


@pytest_asyncio.fixture
async def sign_up(new_client):
    async def _sign_up(name: str, code: str = "test-code") -> httpx.AsyncClient:
        client = new_client()
        answer = await client.post("/api/auth/signup", json={
            "name": name, "email": f"{name.lower()}@team.test",
            "password": "correct horse", "team_code": code,
        })
        assert answer.status_code == 201, answer.text
        client.user_id = answer.json()["id"]
        return client

    return _sign_up


@pytest.fixture
def make_email():
    def _make(id: str, reply_to: str | None = None, minute: int = 0, **changes) -> dict:
        return {
            "id": id, "reply_to": reply_to, "from": "jonas@example.com",
            "subject": "Printer is broken", "body": "It does not print.",
            "sent_at": f"2026-12-01T09:{minute:02d}:00+05:30", **changes,
        }

    return _make


@pytest_asyncio.fixture
async def send(new_client):
    client = new_client()

    async def _send(email: dict, key: str = "test-key") -> httpx.Response:
        return await client.post("/api/emails", json=email, headers={"X-API-Key": key})

    return _send


@pytest_asyncio.fixture
async def sql():
    async def _sql(query: str, **values):
        async with SessionFactory() as db:
            return (await db.exec(text(query).bindparams(**values))).all()

    return _sql
