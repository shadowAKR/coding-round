from datetime import date

from pydantic import BaseModel

from app.core.validation import Minutes, Note, WorkDate


class TimeLogIn(BaseModel):
    work_date: WorkDate
    minutes: Minutes
    note: Note = ""


class TimeLogPatch(BaseModel):
    work_date: WorkDate | None = None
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
