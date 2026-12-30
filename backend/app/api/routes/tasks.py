from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, Db
from app.schemas.email import EmailAccepted
from app.schemas.task import ReplyIn, TaskDetail, TaskOut, TaskPage, TaskPatch, View
from app.services import task_service

router = APIRouter(prefix="/api/tasks", tags=["tasks"])
TaskId = Annotated[int, Path(ge=1, le=2**31 - 1)]


@router.get("")
async def list_tasks(
    user: CurrentUser, db: Db, view: View = "open",
    q: Annotated[str, Query(max_length=200)] = "", cursor: str | None = None,
) -> TaskPage:
    return await task_service.list_tasks(db, user, view, q, cursor)


@router.get("/{task_id}")
async def get_task(
    task_id: TaskId, user: CurrentUser, db: Db, emails: Annotated[int, Query(ge=1, le=1000)] = 50
) -> TaskDetail:
    return await task_service.get_detail(db, user, task_id, emails)


@router.post("/{task_id}/take")
async def take(task_id: TaskId, user: CurrentUser, db: Db) -> TaskOut:
    return await task_service.take(db, user, task_id)


@router.patch("/{task_id}")
async def update(task_id: TaskId, patch: TaskPatch, user: CurrentUser, db: Db) -> TaskOut:
    return await task_service.update(db, user, task_id, patch)


@router.post("/{task_id}/reply", status_code=201)
async def reply(task_id: TaskId, data: ReplyIn, user: CurrentUser, db: Db, response: Response) -> EmailAccepted:
    accepted = await task_service.reply(db, user, task_id, data)
    if accepted.duplicate:
        response.status_code = 200
    return accepted
