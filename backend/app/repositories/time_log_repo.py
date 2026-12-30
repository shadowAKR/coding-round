from datetime import date

from sqlalchemy import func, update
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Task, TimeLog, User


def _query():
    return (
        select(TimeLog, Task.subject, User.name)
        .join(Task, col(Task.id) == TimeLog.task_id)
        .join(User, col(User.id) == TimeLog.user_id)
        .order_by(col(TimeLog.work_date).desc(), col(TimeLog.id).desc())
    )


async def get(db: AsyncSession, log_id: int) -> TimeLog | None:
    return await db.get(TimeLog, log_id)


async def with_names(db: AsyncSession, log_id: int) -> tuple[TimeLog, str, str]:
    return (await db.exec(_query().where(TimeLog.id == log_id))).one()


async def for_task(db: AsyncSession, task_id: int) -> list[tuple[TimeLog, str, str]]:
    return list((await db.exec(_query().where(TimeLog.task_id == task_id))).all())


async def for_user(db: AsyncSession, user_id: int, since: date) -> list[tuple[TimeLog, str, str]]:
    return list((await db.exec(_query().where(TimeLog.user_id == user_id, TimeLog.work_date >= since))).all())


async def minutes_on(db: AsyncSession, user_id: int, day: date, except_id: int | None) -> int:
    query = select(func.coalesce(func.sum(TimeLog.minutes), 0)).where(
        TimeLog.user_id == user_id, TimeLog.work_date == day)
    if except_id is not None:
        query = query.where(TimeLog.id != except_id)
    return (await db.exec(query)).one()


async def lock_user(db: AsyncSession, user_id: int) -> None:
    """Entries of one person are saved one after another, so a day's total stays right."""
    await db.exec(select(User.id).where(User.id == user_id).with_for_update())


async def move(db: AsyncSession, from_task: int, to_task: int) -> None:
    await db.exec(update(TimeLog).where(col(TimeLog.task_id) == from_task).values(task_id=to_task))
