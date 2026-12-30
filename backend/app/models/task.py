from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, Column, DateTime, Index, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

_LIVE = text("merged_into_id IS NULL")


class Task(SQLModel, table=True):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'done')", name="ck_tasks_status"),
        Index(
            "ix_tasks_due", "due_at",
            postgresql_where=text("merged_into_id IS NULL AND status = 'open' AND due_at IS NOT NULL"),
        ),
        Index("ix_tasks_recent", "team_id", text("last_email_at DESC"), text("id DESC"), postgresql_where=_LIVE),
        Index("ix_tasks_status_recent", "team_id", "status", text("last_email_at DESC"), text("id DESC"), postgresql_where=_LIVE),
        Index(
            "ix_tasks_assignee_recent",
            "assignee_id", "status", text("last_email_at DESC"), text("id DESC"),
            postgresql_where=_LIVE,
        ),
        Index(
            "ix_tasks_new_reply",
            "team_id", text("last_email_at DESC"), text("id DESC"),
            postgresql_where=text("merged_into_id IS NULL AND has_new_reply"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    team_id: int = Field(foreign_key="teams.id")
    subject: str
    sender: str
    status: str = "open"
    assignee_id: int | None = Field(default=None, foreign_key="users.id")
    # Goes up by one with every change; edits must name the version they saw
    version: int = 1
    has_new_reply: bool = False
    email_count: int = 0
    last_email_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    due_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    merged_into_id: int | None = Field(default=None, foreign_key="tasks.id")
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False),
    )


class TaskEvent(SQLModel, table=True):
    __tablename__ = "task_events"

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id", index=True)
    actor_id: int | None = Field(default=None, foreign_key="users.id")
    kind: str
    details: dict[str, Any] = Field(
        default_factory=dict, sa_column=Column(JSONB, nullable=False, server_default="{}")
    )
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False),
    )
