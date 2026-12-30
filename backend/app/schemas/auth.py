from pydantic import BaseModel

from app.core.validation import EmailAddress, LoginPassword, Name, Password, TeamCode


class SignupIn(BaseModel):
    name: Name
    email: EmailAddress
    password: Password
    team_code: TeamCode


class LoginIn(BaseModel):
    email: EmailAddress
    password: LoginPassword


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    team: str
    timezone: str  # "today" on the screens is the team's day, as in the API
