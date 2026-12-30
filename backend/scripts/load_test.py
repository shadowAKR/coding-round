"""20 signed-in people use the app while emails arrive: python -m scripts.load_test --password <demo password>"""
import argparse
import asyncio
import json
import random
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime

import httpx
import websockets

from app.core.config import settings

READS = {
    "list: open": {"view": "open"},
    "list: mine": {"view": "mine"},
    "list: done": {"view": "done"},
    "list: new replies": {"view": "new_replies"},
    "search: rare word": {"view": "all", "q": "ref4242"},
    "search: common word (every email)": {"view": "all", "q": "hello"},
    "search: topic": {"view": "all", "q": "printer"},
    "search: two words": {"view": "all", "q": "invoice banado"},
    "search: first letter": {"view": "all", "q": "p"},
    "search: common + rare": {"view": "all", "q": "hello ref777"},
    "search: common, two that barely meet": {"view": "all", "q": "hello ref77 printer"},
    "search: no match": {"view": "all", "q": "zzzz"},
}


def email(id: str, reply_to: str | None = None) -> dict:
    return {"id": id, "reply_to": reply_to, "from": "load@example.com", "subject": "Load test printer",
            "body": "Hello, the printer is broken again. " * 5, "sent_at": datetime.now(UTC).isoformat()}


def show(name: str, times: list[float]) -> float:
    ordered = sorted(t * 1000 for t in times)
    at = lambda share: ordered[min(len(ordered) - 1, int(len(ordered) * share))]  # noqa: E731
    print(f"{name:<40}{len(ordered):>7}{at(.5):>9.1f}{at(.95):>9.1f}{at(.99):>9.1f}{ordered[-1]:>9.1f}")
    return ordered[-1]


async def main(url: str, password: str, seconds: int, pause: float) -> None:
    times: dict[str, list[float]] = defaultdict(list)
    errors: list[str] = []
    key = {"X-API-Key": settings.ingest_api_key}
    people = [httpx.AsyncClient(base_url=url, timeout=30) for _ in range(20)]
    for n, person in enumerate(people, 1):
        (await person.post("/api/auth/login", json={"email": f"member{n}@demo.test", "password": password})).raise_for_status()
    end = time.perf_counter() + seconds

    async def timed(name, call):
        start = time.perf_counter()
        answer = await call
        times[name].append(time.perf_counter() - start)
        if answer.status_code not in (200, 201):
            errors.append(f"{name}: {answer.status_code}")
        return answer

    async def read(person):
        await asyncio.sleep(random.uniform(0, pause))  # people do not all click in the same millisecond
        while time.perf_counter() < end:
            name = random.choice(list(READS))
            answer = await timed(name, person.get("/api/tasks", params=READS[name]))
            if items := answer.json().get("items"):
                await timed("open a task", person.get(f"/api/tasks/{random.choice(items)['id']}"))
            await asyncio.sleep(random.uniform(0.5, 1.5) * pause)

    async def intake():
        previous = None
        while time.perf_counter() < end:
            id = f"load-{uuid.uuid4()}"
            await timed("receive an email", people[0].post("/api/emails", json=email(id, previous), headers=key))
            previous = id if random.random() < 0.6 else None
            await asyncio.sleep(0.1)

    async def live():
        """One person changes a task; time until another person's browser is told."""
        cookie = "; ".join(f"{k}={v}" for k, v in people[1].cookies.items())
        async with websockets.connect(url.replace("http", "ws") + "/api/ws", additional_headers={"Cookie": cookie}) as ws:
            created = await people[0].post("/api/emails", json=email(f"live-{uuid.uuid4()}"), headers=key)
            id = created.json()["task_id"]
            task = (await people[0].get(f"/api/tasks/{id}")).json()
            while json.loads(await ws.recv()).get("id") != id:
                pass
            while time.perf_counter() < end:
                status = "done" if task["status"] == "open" else "open"
                start = time.perf_counter()
                request = asyncio.create_task(
                    people[0].patch(f"/api/tasks/{id}", json={"version": task["version"], "status": status}))
                while json.loads(await asyncio.wait_for(ws.recv(), 5)).get("id") != id:
                    pass
                times["live: change seen by another"].append(time.perf_counter() - start)
                task = (await request).json()
                await asyncio.sleep(0.1)

    async def idle_browser(person):
        cookie = "; ".join(f"{k}={v}" for k, v in person.cookies.items())
        async with websockets.connect(url.replace("http", "ws") + "/api/ws", additional_headers={"Cookie": cookie}) as ws:
            while (left := end - time.perf_counter()) > 0:
                try:
                    await asyncio.wait_for(ws.recv(), left)
                except TimeoutError:
                    return

    await asyncio.gather(*(read(p) for p in people), *(idle_browser(p) for p in people), intake(), live())
    print(f"\n20 people, {seconds} s, average pause {pause} s. Milliseconds:")
    print(f"{'':<40}{'count':>7}{'p50':>9}{'p95':>9}{'p99':>9}{'max':>9}")
    worst = 0.0
    for name in sorted(times):
        slowest = show(name, times[name])
        if name.startswith(("list", "search")):
            worst = max(worst, slowest)
    reads = sum(len(v) for k, v in times.items() if k.startswith(("list", "search")))
    over = sum(t > 0.2 for k, v in times.items() if k.startswith(("list", "search")) for t in v)
    print(f"Errors: {len(errors)} {errors[:3]}. Lists and searches: {reads}, over 200 ms: {over}, slowest {worst:.1f} ms")
    for person in people:
        await person.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--password", required=True)
    parser.add_argument("--seconds", type=int, default=20)
    parser.add_argument("--pause", type=float, default=1.0)
    args = parser.parse_args()
    asyncio.run(main(args.url, args.password, args.seconds, args.pause))
