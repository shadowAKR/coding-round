import asyncio
import logging
from datetime import timedelta

from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.database import SessionFactory
from app.core.exceptions import NotFound
from app.models import User
from app.repositories import notification_repo, task_repo
from app.schemas.notification import NotificationOut

log = logging.getLogger("team_inbox")
CHECK_SECONDS = 30


async def remind(db: AsyncSession) -> int:
    added = await notification_repo.create_due(db, timedelta(hours=settings.reminder_hours))
    for team_id, task_id in added:
        await task_repo.notify(db, team_id, task_id)
    await db.commit()
    return len(added)


async def remind_forever() -> None:
    while True:
        try:
            async with SessionFactory() as db:
                await remind(db)
        except Exception as error:  # for example while the database restarts; the next round catches up
            log.warning("Could not check due dates, trying again: %r", error)
        await asyncio.sleep(CHECK_SECONDS)


async def unseen(db: AsyncSession, user: User) -> list[NotificationOut]:
    return [
        NotificationOut(id=id, task_id=task_id, subject=subject, due_at=due_at)
        for id, task_id, subject, due_at in await notification_repo.unseen(db, user.id)
    ]


async def mark_seen(db: AsyncSession, user: User, notification_id: int) -> None:
    if not await notification_repo.mark_seen(db, user.id, notification_id):
        raise NotFound("This is not one of your reminders.")
    await db.commit()
