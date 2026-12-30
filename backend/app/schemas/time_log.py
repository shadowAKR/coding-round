from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.common import CleanStr

Minutes = Annotated[int, Field(ge=1, le=1440)]
Note = Annotated[CleanStr, Field(max_length=500)]


class TimeLogIn(BaseModel):
    work_date: date
    minutes: Minutes
    note: Note = ""


class TimeLogPatch(BaseModel):
    work_date: date | None = None
    minutes: Minutes | None = None
    note: Note | None = None


class TimeLogOut(BaseModel):
    id: int
    task_id: int
    subject: str
    user_id: int
    user_name: str
    work_date: date
    minutes: int
    note: str


class TaskTime(BaseModel):
    total_minutes: int
    items: list[TimeLogOut]


class DayTime(BaseModel):
    work_date: date
    total_minutes: int
    items: list[TimeLogOut]


class MyTime(BaseModel):
    days: list[DayTime]
