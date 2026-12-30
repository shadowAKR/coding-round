"""The form rules. The screens read the same file, so both sides accept and refuse the same input."""
import json
import re
from datetime import date, datetime
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, WrapValidator

from app.core.config import ROOT, settings
from app.schemas.common import storable

VALIDATION: dict[str, Any] = json.loads((ROOT / "shared" / "validation.json").read_text("utf-8"))


def _text(rule_name: str):
    rule = VALIDATION["rules"][rule_name]

    def check(value: str) -> str:
        value = storable(value.strip() if rule["trim"] else value)
        if not rule["min"] <= len(value) <= rule["max"] or not re.search(rule.get("pattern", ""), value):
            raise ValueError(rule["message"])
        return value

    return Annotated[str, AfterValidator(check)]


def _with_message(message: str):
    """Give one clear message for any problem, whatever its kind."""
    def check(value: Any, handler: Any) -> Any:
        try:
            return handler(value)
        except ValueError:
            raise ValueError(message) from None

    return WrapValidator(check)


def team_today() -> date:
    return datetime.now(ZoneInfo(settings.team_timezone)).date()


def _minutes(value: int) -> int:
    if not VALIDATION["minutes"]["min"] <= value <= VALIDATION["minutes"]["max"]:
        raise ValueError
    return value


def _not_future(value: date) -> date:
    if value > team_today():
        raise ValueError
    return value


Name = _text("name")
EmailAddress = Annotated[_text("email"), AfterValidator(str.lower)]
Password = _text("password")
LoginPassword = _text("login_password")
TeamCode = _text("team_code")
Note = _text("note")
Reply = _text("reply")
Minutes = Annotated[int, AfterValidator(_minutes), _with_message(VALIDATION["minutes"]["message"])]
WorkDate = Annotated[date, AfterValidator(_not_future), _with_message(VALIDATION["work_date"]["message"])]
