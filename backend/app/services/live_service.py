"""Passes PostgreSQL notifications on to every browser connected to this process."""
import asyncio
import json
import logging

import asyncpg

from app.core.config import settings

log = logging.getLogger("team_inbox")
RESYNC = json.dumps({"type": "resync"})
_QUEUE_SIZE = 100


class LiveHub:
    def __init__(self) -> None:
        self._queues: set[asyncio.Queue[str]] = set()

    def subscribe(self) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(_QUEUE_SIZE)
        self._queues.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[str]) -> None:
        self._queues.discard(queue)

    def publish(self, message: str) -> None:
        for queue in self._queues:
            if queue.full():  # a slow browser reloads everything instead of missing something
                while not queue.empty():
                    queue.get_nowait()
                message_for_queue = RESYNC
            else:
                message_for_queue = message
            queue.put_nowait(message_for_queue)

    async def listen_forever(self) -> None:
        while True:
            try:
                connection = await asyncpg.connect(settings.database_url, timeout=5)
                try:
                    await connection.add_listener("team_inbox", lambda *args: self.publish(args[3]))
                    self.publish(RESYNC)  # changes may have been missed while disconnected
                    while True:
                        await asyncio.sleep(5)
                        await connection.execute("SELECT 1", timeout=5)
                finally:
                    connection.terminate()
            except Exception as error:
                log.warning("Live updates lost the database, trying again: %r", error)
                await asyncio.sleep(1)


hub = LiveHub()
