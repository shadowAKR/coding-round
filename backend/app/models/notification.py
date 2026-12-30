from datetime import datetime

from sqlalchemy import Column, DateTime, UniqueConstraint
from sqlmodel import Field, SQLModel


class Notification(SQLModel, table=True):
    """A reminder that a task is due soon."""

    __tablename__ = "notifications"
    # One reminder per person and due date, however many server processes look for them
    __table_args__ = (UniqueConstraint("user_id", "task_id", "due_at", name="uq_notifications_once"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    task_id: int = Field(foreign_key="tasks.id")
    due_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    seen_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
