from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.schemas.common import CleanStr

ExternalId = Annotated[CleanStr, Field(min_length=1, max_length=500)]


class EmailIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: ExternalId
    reply_to: ExternalId | None = None
    from_address: Annotated[CleanStr, Field(alias="from", min_length=1, max_length=500)]
    subject: Annotated[CleanStr, Field(max_length=2000)]
    body: Annotated[CleanStr, Field(max_length=2_000_000)]
    sent_at: AwareDatetime


class EmailAccepted(BaseModel):
    id: str
    task_id: int
    duplicate: bool


class EmailOut(BaseModel):
    id: int
    external_id: str
    from_address: str
    subject: str
    text: str | None  # set for plain text emails
    html: str | None  # set for HTML emails, already cleaned
    sent_at: datetime
    author_id: int | None
