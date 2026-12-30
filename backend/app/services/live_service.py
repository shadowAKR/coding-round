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
        self._queues: dict[asyncio.Queue[str], int] = {}

    def subscribe(self, team_id: int) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(_QUEUE_SIZE)
        self._queues[queue] = team_id
        return queue

    def unsubscribe(self, queue: asyncio.Queue[str]) -> None:
        self._queues.pop(queue, None)

    def publish(self, message: str) -> None:
        team = json.loads(message).get("team")  # none for a resync, which everyone gets
        for queue, team_id in self._queues.items():
            if team not in (None, team_id):
                continue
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
