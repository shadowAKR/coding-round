from datetime import date, datetime, timedelta
from itertools import groupby
from zoneinfo import ZoneInfo

from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.exceptions import Forbidden, Invalid, NotFound
from app.models import TimeLog, User
from app.repositories import task_repo, time_log_repo
from app.schemas.time_log import DayTime, MyTime, TaskTime, TimeLogIn, TimeLogOut, TimeLogPatch
from app.services import task_service

DAY_MINUTES = 24 * 60
HISTORY_DAYS = 60


def _today() -> date:
    return datetime.now(ZoneInfo(settings.team_timezone)).date()


def _out(row: tuple[TimeLog, str, str]) -> TimeLogOut:
    log, subject, user_name = row
    return TimeLogOut(**log.model_dump(exclude={"created_at"}), subject=subject, user_name=user_name)


async def _check_day(db: AsyncSession, user: User, day: date, minutes: int, except_id: int | None = None) -> None:
    if day > _today():
        raise Invalid("Time can't be logged for a day that has not come yet.")
    await time_log_repo.lock_user(db, user.id)
    logged = await time_log_repo.minutes_on(db, user.id, day, except_id)
    if logged + minutes > DAY_MINUTES:
        raise Invalid(f"That is more than 24 hours on one day. You already logged {logged} minutes.")


async def for_task(db: AsyncSession, user: User, task_id: int) -> TaskTime:
    task = await task_service.find(db, user.team_id, task_id)
    items = [_out(row) for row in await time_log_repo.for_task(db, task.id)]
    return TaskTime(total_minutes=sum(item.minutes for item in items), items=items)


async def mine(db: AsyncSession, user: User) -> MyTime:
    rows = await time_log_repo.for_user(db, user.id, _today() - timedelta(days=HISTORY_DAYS))
    days = []
    for day, group in groupby((_out(row) for row in rows), key=lambda item: item.work_date):
        items = list(group)
        days.append(DayTime(work_date=day, total_minutes=sum(i.minutes for i in items), items=items))
    return MyTime(days=days)


async def add(db: AsyncSession, user: User, task_id: int, data: TimeLogIn) -> TimeLogOut:
    task = await task_service.lock_one(db, user, task_id)
    if task.assignee_id != user.id:
        raise Forbidden("Only the person who has this task can log time on it.")
    await _check_day(db, user, data.work_date, data.minutes)
    log = TimeLog(task_id=task.id, user_id=user.id, **data.model_dump())
    db.add(log)
    await db.flush()
    _record(db, log, user, "time_logged")
    return await _finish(db, user, log)


async def _own(db: AsyncSession, user: User, log_id: int) -> TimeLog:
    """The task row is locked first, as everywhere else, so a merge can't move the entry meanwhile."""
    log = await time_log_repo.get(db, log_id)
    if log is None or log.user_id != user.id:
        raise NotFound("This is not one of your time entries.")
    await task_service.lock_one(db, user, log.task_id)
    return log


async def update(db: AsyncSession, user: User, log_id: int, patch: TimeLogPatch) -> TimeLogOut:
    log = await _own(db, user, log_id)
    changes = {k: v for k, v in patch.model_dump(exclude_unset=True).items() if v is not None}
    await _check_day(
        db, user, changes.get("work_date", log.work_date), changes.get("minutes", log.minutes), log.id)
    log.sqlmodel_update(changes)
    db.add(log)
    _record(db, log, user, "time_changed")
    return await _finish(db, user, log)


async def delete(db: AsyncSession, user: User, log_id: int) -> None:
    log = await _own(db, user, log_id)
    _record(db, log, user, "time_removed")
    await db.delete(log)
    await task_repo.notify(db, user.team_id, log.task_id)
    await db.commit()


def _record(db: AsyncSession, log: TimeLog, user: User, kind: str) -> None:
    task_repo.add_event(db, log.task_id, kind, user.id, minutes=log.minutes, day=log.work_date.isoformat())


async def _finish(db: AsyncSession, user: User, log: TimeLog) -> TimeLogOut:
    await task_repo.notify(db, user.team_id, log.task_id)
    await db.commit()
    return _out(await time_log_repo.with_names(db, log.id))
