from typing import Any

import nh3

from app.schemas.email import EmailOut
from app.services.search_text import is_html

# No images: they could tell the sender when an email is read
_TAGS = nh3.ALLOWED_TAGS - {"img"}


def clean_html(body: str) -> str:
    return nh3.clean(
        body, tags=_TAGS, link_rel="noopener noreferrer", url_schemes={"http", "https", "mailto", "tel"}
    )


def email_out(row: Any) -> EmailOut:
    # Replies written in the app are always plain text
    as_html = row.author_id is None and is_html(row.body)
    return EmailOut(
        id=row.id, external_id=row.external_id, from_address=row.from_address, subject=row.subject,
        text=None if as_html else row.body, html=clean_html(row.body) if as_html else None,
        sent_at=row.sent_at, author_id=row.author_id,
    )
