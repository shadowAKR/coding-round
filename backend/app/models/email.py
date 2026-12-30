from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlmodel import Field, SQLModel


class Email(SQLModel, table=True):
    __tablename__ = "emails"
    __table_args__ = (
        # Two teams may receive the same email
        UniqueConstraint("team_id", "external_id", name="uq_emails_team_external_id"),
        Index("ix_emails_team_reply_to", "team_id", "reply_to"),
        Index("ix_emails_task_sent", "task_id", "sent_at", "id"),
        Index("ix_emails_search", "search_vector", postgresql_using="gin"),
    )

    id: int | None = Field(default=None, primary_key=True)
    team_id: int = Field(foreign_key="teams.id")
    external_id: str
    # Not a foreign key: a reply may arrive before the email it answers
    reply_to: str | None = None
    task_id: int = Field(foreign_key="tasks.id")
    from_address: str
    subject: str
    body: str
    sent_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    received_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False),
    )
    # Set when a team member wrote the email in the app
    author_id: int | None = Field(default=None, foreign_key="users.id")
    search_vector: Any = Field(sa_column=Column(TSVECTOR, nullable=False))
