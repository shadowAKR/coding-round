from typing import Any

from sqlalchemy import ARRAY, Text, cast, func, insert, or_, update
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Email

# Everything except the search index entry, which is never needed in Python
_COLUMNS = [c for c in Email.__table__.c if c.name != "search_vector"]


async def by_external_id(db: AsyncSession, team_id: int, external_id: str) -> Any | None:
    query = select(*_COLUMNS).where(col(Email.team_id) == team_id, col(Email.external_id) == external_id)
    return (await db.exec(query)).first()


async def related_task_ids(
    db: AsyncSession, team_id: int, external_id: str, reply_to: str | None
) -> list[int]:
    """Tasks that hold a reply to this email, its parent, or another reply to that parent."""
    matches = [col(Email.reply_to) == external_id]
    if reply_to is not None:
        matches += [col(Email.external_id) == reply_to, col(Email.reply_to) == reply_to]
    query = select(Email.task_id).where(Email.team_id == team_id, or_(*matches)).distinct()
    return list((await db.exec(query)).all())


async def add(db: AsyncSession, index_words: list[str], **values: Any) -> None:
    vector = func.array_to_tsvector(cast(index_words, ARRAY(Text)))
    await db.exec(insert(Email).values(search_vector=vector, **values))


async def move(db: AsyncSession, from_task: int, to_task: int) -> None:
    await db.exec(update(Email).where(col(Email.task_id) == from_task).values(task_id=to_task))


async def summary(db: AsyncSession, task_id: int) -> Any:
    """The first email names the task; the count and newest date go in the list."""
    totals = (
        await db.exec(select(func.count(), func.max(Email.sent_at)).where(Email.task_id == task_id))
    ).one()
    first = (
        await db.exec(
            select(Email.subject, Email.from_address)
            .where(Email.task_id == task_id)
            .order_by(col(Email.sent_at), col(Email.id))
            .limit(1)
        )
    ).one()
    return totals, first


async def latest(db: AsyncSession, task_id: int, limit: int) -> list[Any]:
    query = (
        select(*_COLUMNS)
        .where(col(Email.task_id) == task_id)
        .order_by(col(Email.sent_at).desc(), col(Email.id).desc())
        .limit(limit)
    )
    return list(reversed((await db.exec(query)).all()))
