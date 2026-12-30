"""Kill the app and the database while emails arrive, then look for every accepted email.

Run from backend/ with the Compose stack up: python -m scripts.crash_test
"""
import asyncio
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx

from app.core.config import settings

ROOT = Path(__file__).resolve().parents[2]
URL = "http://127.0.0.1:8000"


def compose(*args: str) -> str:
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


async def main() -> None:
    run = f"crash-{uuid.uuid4().hex[:8]}"
    accepted: list[str] = []
    refused = 0
    running = True

    async def sender(worker: int) -> None:
        nonlocal refused
        number = 0
        async with httpx.AsyncClient(base_url=URL, timeout=5) as client:
            while running:
                number += 1
                id = f"{run}-{worker}-{number}"
                body = {"id": id, "reply_to": None, "from": "crash@example.com", "subject": "Crash test",
                        "body": "Is it still there?", "sent_at": datetime.now(UTC).isoformat()}
                try:
                    answer = await client.post("/api/emails", json=body, headers={"X-API-Key": settings.ingest_api_key})
                except httpx.HTTPError:
                    refused += 1  # no answer: a real sender would send it again
                    await asyncio.sleep(0.05)
                    continue
                if answer.status_code == 201:
                    accepted.append(id)
                else:
                    refused += 1
                    await asyncio.sleep(0.05)

    senders = [asyncio.create_task(sender(n)) for n in range(8)]
    for service in ("app", "db") * 3:
        await asyncio.sleep(2)
        before = len(accepted)
        await asyncio.to_thread(compose, "kill", "-s", "KILL", service)
        killed = time.perf_counter()
        await asyncio.to_thread(compose, "start", service)
        at_restart = len(accepted)
        while len(accepted) <= at_restart and time.perf_counter() - killed < 60:
            await asyncio.sleep(0.05)
        print(f"SIGKILL {service}: {before} accepted before, accepting again after {time.perf_counter() - killed:.1f} s")
    await asyncio.sleep(2)
    running = False
    await asyncio.gather(*senders)

    stored = set(compose(
        "exec", "-T", "db", "psql", "-U", "postgres", "-d", "team_inbox", "-Atc",
        f"SELECT external_id FROM emails WHERE external_id LIKE '{run}-%'").split())
    missing = set(accepted) - stored
    print(f"Accepted: {len(accepted)}. Not accepted while down: {refused}. Missing after the crashes: {len(missing)}")
    if missing:
        raise SystemExit(f"LOST: {sorted(missing)[:10]}")


if __name__ == "__main__":
    asyncio.run(main())
