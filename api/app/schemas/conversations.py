import unicodedata
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

from app.models.enums import MessageRole


class LastMessage(BaseModel):
    role: MessageRole
    body: str
    created_at: datetime


class ConversationSummary(BaseModel):
    id: UUID
    title: str
    updated_at: datetime
    last_message: LastMessage | None = None  # left out of a new, empty chat


class MessageOut(BaseModel):
    id: UUID
    role: MessageRole
    body: str
    created_at: datetime


class Thread(BaseModel):
    id: UUID
    title: str
    messages: list[MessageOut]
    # A reply is being written right now (LOCAL-0606). The thread shows dots and polls
    replying: bool = False


MessageBody = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=4000),
    # Stored in NFC, as the database requires
    AfterValidator(lambda s: unicodedata.normalize('NFC', s)),
]


class SendMessage(BaseModel):
    model_config = ConfigDict(extra='forbid')

    id: UUID  # made by the browser, so a double tap or a Retry can't save it twice
    body: MessageBody
