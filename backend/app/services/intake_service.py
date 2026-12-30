from datetime import UTC, datetime

from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.exceptions import Conflict
from app.models import Task
from app.repositories import email_repo, task_repo, time_log_repo
from app.schemas.email import EmailAccepted, EmailIn
from app.services.search_text import index_words


def _as_duplicate(existing, data: EmailIn, author_id: int | None) -> EmailAccepted:
    if author_id is not None:  # Send pressed twice: the time and the email it answers may differ
        same = existing.author_id == author_id and existing.body == data.body
    else:
        same = existing.author_id is None and (
            existing.reply_to == data.reply_to
            and existing.from_address == data.from_address
            and existing.subject == data.subject
            and existing.body == data.body
            and existing.sent_at == data.sent_at
        )
    if not same:
        raise Conflict(f"Another email with the id {data.id!r} was already saved.")
    return EmailAccepted(id=data.id, task_id=existing.task_id, duplicate=True)


async def _merge(db: AsyncSession, keep: Task, other: Task) -> None:
    """The email that just arrived shows that two tasks are one conversation."""
    await email_repo.move(db, other.id, keep.id)
    await task_repo.move_events(db, other.id, keep.id)
    await time_log_repo.move(db, other.id, keep.id)
    task_repo.add_event(
        db, keep.id, "merged", other_task_id=other.id, other_assignee_id=other.assignee_id,
        other_status=other.status,
    )
    keep.due_at = min(filter(None, (keep.due_at, other.due_at)), default=None)
    if keep.assignee_id is None:
        keep.assignee_id = other.assignee_id
    if other.status == "open":
        keep.status = "open"
    other.merged_into_id = keep.id
    other.version += 1
    db.add(other)
    await task_repo.notify(db, other.team_id, other.id)


async def receive(
    db: AsyncSession, team_id: int, data: EmailIn, author_id: int | None = None
) -> EmailAccepted:
    """Save an email and file it in its conversation. Returns only after the commit."""
    if existing := await email_repo.by_external_id(db, team_id, data.id):
        return _as_duplicate(existing, data, author_id)
    search_words = index_words(data.from_address, data.subject, data.body)

    # From here on one email at a time, so an email and its reply always see each other
    await task_repo.lock_intake(db, team_id)
    if existing := await email_repo.by_external_id(db, team_id, data.id):
        return _as_duplicate(existing, data, author_id)

    task_ids = await email_repo.related_task_ids(db, team_id, data.id, data.reply_to)
    if task_ids:
        task, *others = await task_repo.lock(db, team_id, task_ids)
        for other in others:
            await _merge(db, task, other)
        task.version += 1
    else:
        task = Task(
            team_id=team_id, subject=data.subject, sender=data.from_address, last_email_at=data.sent_at
        )
        db.add(task)
        await db.flush()

    await email_repo.add(
        db, search_words,
        team_id=team_id, external_id=data.id, reply_to=data.reply_to, task_id=task.id,
        from_address=data.from_address, subject=data.subject, body=data.body,
        sent_at=data.sent_at, author_id=author_id,
    )
    (count, newest), first = await email_repo.summary(db, task.id)
    task.subject, task.sender = first.subject, first.from_address
    task.email_count = count
    # A wrong clock on the sender's side must not pin a task to the top
    task.last_email_at = min(newest, datetime.now(UTC))
    task.has_new_reply = task.status == "done" and (task.has_new_reply or author_id is None)
    db.add(task)
    task_repo.add_event(db, task.id, "email", author_id, sender=data.from_address)
    await task_repo.notify(db, team_id, task.id)
    await db.commit()
    return EmailAccepted(id=data.id, task_id=task.id, duplicate=False)
