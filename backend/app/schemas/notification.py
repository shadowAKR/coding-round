from datetime import datetime

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    task_id: int
    subject: str
    due_at: datetime
