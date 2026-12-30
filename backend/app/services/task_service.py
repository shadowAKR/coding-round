import base64
import binascii
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.exceptions import Conflict, Invalid, NotFound
from app.core.validation import VALIDATION
from app.models import Task, User
from app.repositories import email_repo, task_repo, user_repo
from app.schemas.email import EmailAccepted, EmailIn
from app.schemas.task import EventOut, ReplyIn, TaskDetail, TaskOut, TaskPage, TaskPatch
from app.services import intake_service
from app.services.email_view import email_out
from app.services.search_text import to_tsquery

PAGE_SIZE = 50


def _out(task: Task, assignee_name: str | None) -> TaskOut:
    return TaskOut(**task.model_dump(include=set(TaskOut.model_fields)), assignee_name=assignee_name)


async def _with_name(db: AsyncSession, task: Task) -> TaskOut:
    person = await user_repo.by_id(db, task.assignee_id) if task.assignee_id else None
    return _out(task, person.name if person else None)


def _encode_cursor(task: Task) -> str:
    return base64.urlsafe_b64encode(f"{task.last_email_at.isoformat()}|{task.id}".encode()).decode()


def _decode_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        moment, task_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        parsed = datetime.fromisoformat(moment)
        if parsed.tzinfo is None:
            raise ValueError
        return parsed, int(task_id)
    except (ValueError, binascii.Error):
        raise Invalid("The page position is not valid.") from None


async def list_tasks(db: AsyncSession, user: User, view: str, q: str, cursor: str | None) -> TaskPage:
    tsquery = to_tsquery(q)
    if q.strip() and tsquery is None:
        return TaskPage(items=[], next_cursor=None)  # only punctuation: nothing can match
    position = _decode_cursor(cursor) if cursor else None
    rows = await task_repo.page(db, user.team_id, view, user.id, tsquery, position, PAGE_SIZE + 1)
    more, rows = len(rows) > PAGE_SIZE, rows[:PAGE_SIZE]
    return TaskPage(
        items=[_out(task, name) for task, name in rows],
        next_cursor=_encode_cursor(rows[-1][0]) if more else None,
    )


async def find(db: AsyncSession, team_id: int, task_id: int) -> Task:
    """Follow merges, so an old link still opens the conversation."""
    task = await task_repo.get(db, team_id, task_id)
    while task and task.merged_into_id:
        task = await task_repo.get(db, team_id, task.merged_into_id)
    if task is None:
        raise NotFound("This task does not exist.")
    return task


async def get_detail(db: AsyncSession, user: User, task_id: int, email_limit: int) -> TaskDetail:
    task = await find(db, user.team_id, task_id)
    out = await _with_name(db, task)
    emails = await email_repo.latest(db, task.id, email_limit)
    events = await task_repo.events(db, task.id, 50)
    return TaskDetail(
        **out.model_dump(),
        emails=[email_out(row) for row in emails],
        events=[EventOut(actor_name=name, **event.model_dump(exclude={"task_id", "actor_id"})) for event, name in events],
    )


async def _conflict(db: AsyncSession, message: str, task: Task) -> Conflict:
    return Conflict(message, task=await _with_name(db, task))


async def take(db: AsyncSession, user: User, task_id: int) -> TaskOut:
    if await task_repo.take(db, user.team_id, task_id, user.id):
        task_repo.add_event(db, task_id, "taken", user.id)
        await task_repo.notify(db, user.team_id, task_id)
        await db.commit()
        return await _with_name(db, await find(db, user.team_id, task_id))

    task = await find(db, user.team_id, task_id)
    if task.id != task_id:
        raise await _conflict(db, "This task was joined with another one. Please look at it again.", task)
    if task.assignee_id == user.id and task.status == "open":
        return await _with_name(db, task)  # a double click
    if task.status == "done":
        raise await _conflict(db, "This task is already done.", task)
    holder = await _with_name(db, task)
    raise await _conflict(db, f"{holder.assignee_name} already took this task.", task)


async def _what_changed(db: AsyncSession, task: Task) -> str:
    latest = await task_repo.last_change(db, task.id)
    if latest:
        event, name = latest
        if event.kind == "email" and name:
            return f"{name} wrote a reply"
        if event.kind == "email":
            return "A new email arrived in this task"
        if event.kind == "merged":
            return "This task was joined with another one"
        if name:
            return f"{name} changed this task"
    return "This task changed"


async def lock_one(db: AsyncSession, user: User, task_id: int) -> Task:
    locked = await task_repo.lock(db, user.team_id, [task_id])
    if not locked:
        raise NotFound("This task does not exist.")
    task = locked[0]
    if task.merged_into_id:
        target = await find(db, user.team_id, task_id)
        raise await _conflict(db, "This task was joined with another one. Please look at it again.", target)
    return task


async def update(db: AsyncSession, user: User, task_id: int, patch: TaskPatch) -> TaskOut:
    task = await lock_one(db, user, task_id)
    if task.version != patch.version:
        reason = await _what_changed(db, task)
        raise await _conflict(
            db, f"{reason} after you opened it. Your change was not saved. Check it and try again.", task
        )

    sent = patch.model_fields_set
    changes: list[tuple[str, dict[str, Any]]] = []
    if "assignee_id" in sent and patch.assignee_id != task.assignee_id:
        person = await user_repo.by_id(db, patch.assignee_id) if patch.assignee_id else None
        if patch.assignee_id and (person is None or person.team_id != user.team_id):
            raise Invalid("This person is not in the team.")
        previous = await user_repo.by_id(db, task.assignee_id) if task.assignee_id else None
        task.assignee_id = patch.assignee_id
        changes.append(("assigned", {"to": person and person.name, "from": previous and previous.name}))
    if "status" in sent and patch.status != task.status:
        task.status = patch.status
        task.has_new_reply = False
        changes.append(("done" if patch.status == "done" else "reopened", {}))
    if "due_at" in sent and patch.due_at != task.due_at:
        if patch.due_at and patch.due_at <= datetime.now(UTC):
            raise Invalid(VALIDATION["due_at"]["message"])
        task.due_at = patch.due_at
        changes.append(("due", {"at": patch.due_at and patch.due_at.isoformat()}))
    if "has_new_reply" in sent and task.has_new_reply:
        task.has_new_reply = False
        changes.append(("seen", {}))

    if changes:
        task.version += 1
        db.add(task)
        for kind, details in changes:
            task_repo.add_event(db, task.id, kind, user.id, **details)
        await task_repo.notify(db, user.team_id, task.id)
    await db.commit()
    return await _with_name(db, task)


async def reply(db: AsyncSession, user: User, task_id: int, data: ReplyIn) -> EmailAccepted:
    """Saved like any other email of the conversation. Nothing is sent: there is no mail server."""
    task = await find(db, user.team_id, task_id)
    latest = (await email_repo.latest(db, task.id, 1))[0]
    subject = task.subject if task.subject.lower().startswith("re:") else f"Re: {task.subject}"
    email = EmailIn(
        id=f"app-{data.id}",
        reply_to=latest.external_id,
        from_address=f"{user.name} <{user.email}>",
        subject=subject[:2000],
        body=data.body,
        # Below the email it answers, even if that sender's clock is ahead
        sent_at=max(datetime.now(UTC), latest.sent_at + timedelta(milliseconds=1)),
    )
    return await intake_service.receive(db, user.team_id, email, user.id)
