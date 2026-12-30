from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import CurrentUser, Db
from app.api.routes.tasks import TaskId
from app.schemas.time_log import MyTime, TaskTime, TimeLogIn, TimeLogOut, TimeLogPatch
from app.services import time_log_service

router = APIRouter(prefix="/api", tags=["time logs"])
LogId = Annotated[int, Path(ge=1, le=2**31 - 1)]


@router.get("/tasks/{task_id}/time-logs")
async def for_task(task_id: TaskId, user: CurrentUser, db: Db) -> TaskTime:
    return await time_log_service.for_task(db, user, task_id)


@router.post("/tasks/{task_id}/time-logs", status_code=201)
async def add(task_id: TaskId, data: TimeLogIn, user: CurrentUser, db: Db) -> TimeLogOut:
    return await time_log_service.add(db, user, task_id, data)


@router.get("/time-logs/mine")
async def mine(user: CurrentUser, db: Db) -> MyTime:
    return await time_log_service.mine(db, user)


@router.patch("/time-logs/{log_id}")
async def update(log_id: LogId, patch: TimeLogPatch, user: CurrentUser, db: Db) -> TimeLogOut:
    return await time_log_service.update(db, user, log_id, patch)


@router.delete("/time-logs/{log_id}", status_code=204)
async def delete(log_id: LogId, user: CurrentUser, db: Db) -> None:
    await time_log_service.delete(db, user, log_id)
