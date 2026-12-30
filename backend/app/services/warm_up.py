import asyncio
import logging

from app.core.database import SessionFactory
from app.repositories import task_repo

log = logging.getLogger("team_inbox")
CONNECTIONS = 10


async def warm_up() -> None:
    """Open the connections before the first person arrives; opening one takes far longer than a query."""
    ready = asyncio.Barrier(CONNECTIONS)

    async def one() -> None:
        async with SessionFactory() as db:
            for tsquery in (None, "'warm':*"):
                await task_repo.page(db, 0, "open", 0, tsquery, None, 1)
            await ready.wait()  # keep it open until all are, so that each one is a new connection

    try:
        async with asyncio.timeout(10), asyncio.TaskGroup() as group:
            for _ in range(CONNECTIONS):
                group.create_task(one())
    except Exception as error:  # the app also starts while the database is still down
        log.warning("Could not warm up the database connections: %r", error)
