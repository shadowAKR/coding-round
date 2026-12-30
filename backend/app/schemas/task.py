from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from app.core.validation import Reply
from app.schemas.email import EmailOut

View = Literal["open", "mine", "unassigned", "new_replies", "done", "all"]


class TaskOut(BaseModel):
    id: int
    subject: str
    sender: str
    status: str
    assignee_id: int | None
    assignee_name: str | None
    version: int
    has_new_reply: bool
    email_count: int
    last_email_at: datetime
    due_at: datetime | None


class EventOut(BaseModel):
    id: int
    kind: str
    actor_name: str | None
    details: dict[str, Any]
    created_at: datetime


class TaskDetail(TaskOut):
    emails: list[EmailOut]
    events: list[EventOut]


class TaskPage(BaseModel):
    items: list[TaskOut]
    next_cursor: str | None


class TaskPatch(BaseModel):
    """Only the fields that are sent change. version is the one the person saw."""

    version: int
    status: Literal["open", "done"] = "open"
    assignee_id: int | None = Field(default=None, ge=1, le=2**31 - 1)
    has_new_reply: Literal[False] = False
    due_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _something_to_change(self) -> "TaskPatch":
        if not self.model_fields_set - {"version"}:
            raise ValueError("Nothing to change")
        return self


class ReplyIn(BaseModel):
    """The browser makes the id, so pressing Send twice saves one reply."""

    id: UUID
    body: Reply
