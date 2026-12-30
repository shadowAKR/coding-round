from typing import Annotated

from pydantic import AfterValidator


def storable(value: str) -> str:
    if "\x00" in value:  # PostgreSQL cannot store it
        raise ValueError("This text must not contain NUL characters.")
    try:
        value.encode()
    except UnicodeEncodeError:
        raise ValueError("This text must be valid Unicode text.") from None
    return value


CleanStr = Annotated[str, AfterValidator(storable)]
