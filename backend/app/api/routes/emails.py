from fastapi import APIRouter, Depends, Response

from app.api.deps import Db, require_api_key
from app.schemas.email import EmailAccepted, EmailIn
from app.services import intake_service

router = APIRouter(prefix="/api/emails", tags=["emails"])


@router.post("", status_code=201, dependencies=[Depends(require_api_key)])
async def receive(data: EmailIn, db: Db, response: Response) -> EmailAccepted:
    """201: saved. 200: the same email was already saved. Both mean it is safely stored."""
    accepted = await intake_service.receive(db, data)
    if accepted.duplicate:
        response.status_code = 200
    return accepted
