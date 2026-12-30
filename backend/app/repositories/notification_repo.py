from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Notification, Task


async def create_due(db: AsyncSession, ahead: timedelta) -> list[tuple[int, int]]:
    """Add the missing reminders. Returns (team, task) of each new one."""
    due = (
        select(Task.assignee_id, Task.id, Task.due_at)
        .where(
            Task.status == "open",
            col(Task.merged_into_id).is_(None),
            col(Task.assignee_id).is_not(None),
            col(Task.due_at) <= func.now() + ahead,
        )
        .order_by(col(Task.id))  # the same order as a merge, so the two cannot block each other
    )
    added = (
        insert(Notification)
        .from_select(["user_id", "task_id", "due_at"], due)
        .on_conflict_do_nothing()
        .returning(col(Notification.task_id))
    )
    task_ids = [row[0] for row in (await db.exec(added)).all()]
    if not task_ids:
        return []
    return list((await db.exec(select(Task.team_id, Task.id).where(col(Task.id).in_(task_ids)))).all())


async def unseen(db: AsyncSession, user_id: int) -> list[tuple[int, int, str, datetime]]:
    """Leaves out reminders that no longer apply: done, given away, or another due date."""
    query = (
        select(Notification.id, Task.id, Task.subject, Task.due_at)
        .join(Task, col(Task.id) == Notification.task_id)
        .where(
            Notification.user_id == user_id,
            col(Notification.seen_at).is_(None),
            Task.status == "open",
            Task.assignee_id == user_id,
            Task.due_at == Notification.due_at,
            col(Task.merged_into_id).is_(None),
        )
        .order_by(col(Task.due_at))
    )
    return list((await db.exec(query)).all())


async def mark_seen(db: AsyncSession, user_id: int, notification_id: int) -> bool:
    result: Any = await db.exec(
        update(Notification)
        .where(col(Notification.id) == notification_id, col(Notification.user_id) == user_id)
        .values(seen_at=func.now())
    )
    return result.rowcount == 1
