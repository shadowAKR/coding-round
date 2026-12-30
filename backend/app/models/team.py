from sqlmodel import Field, SQLModel


class Team(SQLModel, table=True):
    __tablename__ = "teams"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    # Only hashes are stored. The code lets people join; the key files emails for this team
    code_hash: str = Field(unique=True)
    intake_key_hash: str = Field(unique=True)
