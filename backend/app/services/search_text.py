import html
import re

import nh3

_WORD = re.compile(r"\w+")
_HTML = re.compile(
    r"</?(html|head|body|div|p|br|span|a|b|i|u|em|strong|table|tr|td|th|ul|ol|li|h[1-6]|"
    r"img|svg|script|style|iframe|font|blockquote|pre|hr|form|input|button)([\s/][^>]*)?>",
    re.IGNORECASE,
)
MAX_INDEXED_CHARS = 50_000  # keeps the index entry far below PostgreSQL's 1 MB limit
MAX_WORD = 100


def is_html(body: str) -> bool:
    return _HTML.search(body) is not None


def words(text: str) -> list[str]:
    """Split text the same way when saving an email and when searching."""
    return [word[:MAX_WORD] for word in _WORD.findall(text.lower())]


def index_words(sender: str, subject: str, body: str) -> list[str]:
    if is_html(body):
        body = html.unescape(nh3.clean(re.sub(r"<", " <", body), tags=set()))
    return sorted(set(words(f"{sender} {subject} {body[:MAX_INDEXED_CHARS]}")))


def to_tsquery(text: str) -> str | None:
    """Every word must match the start of a word in the email."""
    found = list(dict.fromkeys(words(text)))[:10]
    return " & ".join(f"'{word}':*" for word in found) or None
