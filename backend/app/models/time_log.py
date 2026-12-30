from datetime import date, datetime

from sqlalchemy import CheckConstraint, Column, DateTime, Index, func
from sqlmodel import Field, SQLModel


class TimeLog(SQLModel, table=True):
    __tablename__ = "time_logs"
    __table_args__ = (
        CheckConstraint("minutes BETWEEN 1 AND 1440", name="ck_time_logs_minutes"),
        Index("ix_time_logs_user_day", "user_id", "work_date"),
    )

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id", index=True)
    user_id: int = Field(foreign_key="users.id")
    work_date: date
    minutes: int
    note: str = ""
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False),
    )
