from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import CurrentUser, Db
from app.schemas.notification import NotificationOut
from app.services import reminder_service

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
async def unseen(user: CurrentUser, db: Db) -> list[NotificationOut]:
    return await reminder_service.unseen(db, user)


@router.post("/{notification_id}/seen", status_code=204)
async def seen(notification_id: Annotated[int, Path(ge=1, le=2**31 - 1)], user: CurrentUser, db: Db) -> None:
    await reminder_service.mark_seen(db, user, notification_id)
