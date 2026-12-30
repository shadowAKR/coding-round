import json
from typing import Any

from sqlalchemy import Text, cast, func, text, tuple_, update
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Email, Task, TaskEvent, User

INTAKE_LOCK = 7_401_001


async def lock_intake(db: AsyncSession, team_id: int) -> None:
    """File the emails of a team one at a time; released when the transaction ends."""
    await db.exec(text("SELECT pg_advisory_xact_lock(:key, :team)").bindparams(key=INTAKE_LOCK, team=team_id))


async def lock(db: AsyncSession, team_id: int, task_ids: list[int]) -> list[Task]:
    query = (
        select(Task)
        .where(col(Task.id).in_(task_ids), Task.team_id == team_id)
        .order_by(col(Task.id))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list((await db.exec(query)).all())


async def get(db: AsyncSession, team_id: int, task_id: int) -> Task | None:
    query = select(Task).where(Task.id == task_id, Task.team_id == team_id).execution_options(populate_existing=True)
    return (await db.exec(query)).first()


async def take(db: AsyncSession, team_id: int, task_id: int, user_id: int) -> bool:
    """One statement decides the winner, so two people can never both get the task."""
    result = await db.exec(
        update(Task)
        .where(
            col(Task.id) == task_id,
            col(Task.team_id) == team_id,
            col(Task.assignee_id).is_(None),
            col(Task.status) == "open",
            col(Task.merged_into_id).is_(None),
        )
        .values(assignee_id=user_id, version=Task.version + 1)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


async def page(
    db: AsyncSession, team_id: int, view: str, user_id: int, tsquery: str | None,
    cursor: tuple[Any, int] | None, limit: int,
) -> list[tuple[Task, str | None]]:
    query = (
        select(Task, User.name)
        .join(User, col(User.id) == Task.assignee_id, isouter=True)
        .where(Task.team_id == team_id, col(Task.merged_into_id).is_(None))
    )
    if view in ("open", "done"):
        query = query.where(Task.status == view)
    elif view == "mine":
        query = query.where(Task.status == "open", Task.assignee_id == user_id)
    elif view == "unassigned":
        query = query.where(Task.status == "open", col(Task.assignee_id).is_(None))
    elif view == "new_replies":
        query = query.where(col(Task.has_new_reply))
    if tsquery:
        matching = select(Email.task_id).where(
            Email.team_id == team_id,
            col(Email.search_vector).op("@@")(cast(cast(tsquery, Text), TSQUERY))
        )
        query = query.where(col(Task.id).in_(matching))
    if cursor:
        query = query.where(tuple_(col(Task.last_email_at), col(Task.id)) < cursor)
    query = query.order_by(col(Task.last_email_at).desc(), col(Task.id).desc()).limit(limit)
    return list((await db.exec(query)).all())


def add_event(db: AsyncSession, task_id: int, kind: str, actor_id: int | None = None, **details: Any) -> None:
    db.add(TaskEvent(task_id=task_id, kind=kind, actor_id=actor_id, details=details))


async def move_events(db: AsyncSession, from_task: int, to_task: int) -> None:
    await db.exec(update(TaskEvent).where(col(TaskEvent.task_id) == from_task).values(task_id=to_task))


async def last_change(db: AsyncSession, task_id: int) -> tuple[TaskEvent, str | None] | None:
    """The newest event that raised the task's version; time entries do not."""
    rows = await events(db, task_id, 1, col(TaskEvent.kind).not_like("time_%"))
    return rows[0] if rows else None


async def events(db: AsyncSession, task_id: int, limit: int, *where: Any) -> list[tuple[TaskEvent, str | None]]:
    query = (
        select(TaskEvent, User.name)
        .join(User, col(User.id) == TaskEvent.actor_id, isouter=True)
        .where(TaskEvent.task_id == task_id, *where)
        .order_by(col(TaskEvent.id).desc())
        .limit(limit)
    )
    return list((await db.exec(query)).all())


async def notify(db: AsyncSession, team_id: int, task_id: int) -> None:
    """Delivered by PostgreSQL only if, and when, this transaction commits."""
    payload = json.dumps({"type": "task", "team": team_id, "id": task_id})
    await db.exec(select(func.pg_notify("team_inbox", payload)))
