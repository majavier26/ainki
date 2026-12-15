from functools import cache
from typing import Annotated
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import Cefr, GlossView


@cache
def _timezones() -> frozenset[str]:
    # tzdata supplies these on Windows, which has no system time zone database
    return frozenset(available_timezones())


def _check_timezone(value: str) -> str:
    if value not in _timezones():
        raise ValueError('must be an IANA time zone name, such as Asia/Manila')
    return value


def _check_email(value: str) -> str:
    local, at, domain = value.partition('@')
    if not (local and at and '.' in domain):
        raise ValueError('must be an email address')
    return value


Timezone = Annotated[str, AfterValidator(_check_timezone)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=320),
    AfterValidator(_check_email),
]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Body(BaseModel):
    model_config = ConfigDict(extra='forbid')


class SignUp(Body):
    email: Email
    password: str = Field(min_length=12, max_length=1024)
    display_name: DisplayName
    timezone: Timezone


class SignIn(Body):
    email: Email
    password: str = Field(max_length=1024)


class MeUpdate(Body):
    timezone: Timezone | None = None
    display_name: DisplayName | None = None


class CurrentLanguage(BaseModel):
    id: UUID
    language_code: str
    language_name: str
    level: Cefr
    gloss_view: GlossView
    target_retention: float


class Me(BaseModel):
    id: UUID
    email: str
    display_name: str
    timezone: str
    gloss_language: str
    current_language: CurrentLanguage | None = None  # left out until a language is picked
