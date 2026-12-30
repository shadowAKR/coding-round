from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.schemas.common import CleanStr, storable


def _email(value: str) -> str:
    value = value.strip().lower()
    local, _, domain = value.partition("@")
    if not local or "." not in domain or "@" in domain or any(c.isspace() for c in value):
        raise ValueError("Enter a valid email address")
    return value


EmailAddress = Annotated[CleanStr, Field(max_length=254), AfterValidator(_email)]
Password = Annotated[CleanStr, Field(min_length=8, max_length=200)]


class SignupIn(BaseModel):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80), AfterValidator(storable)
    ]
    email: EmailAddress
    password: Password
    team_code: Annotated[CleanStr, Field(max_length=200)]


class LoginIn(BaseModel):
    email: EmailAddress
    password: Annotated[CleanStr, Field(max_length=200)]


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    team: str
