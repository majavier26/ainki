import unicodedata
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

from app.gloss.contract import Segment
from app.models.enums import GlossStatus, MessageRole


class LastMessage(BaseModel):
    role: MessageRole
    body: str
    created_at: datetime


class ConversationSummary(BaseModel):
    id: UUID
    title: str
    updated_at: datetime
    last_message: LastMessage | None = None  # left out of a new, empty chat


class SentenceOut(BaseModel):
    """S0-05's sentence row, as the app's sentenceRowSchema reads it."""

    id: int
    language_code: str
    text: str
    translation: str | None = None
    segments: list[Segment]
    position: int


class NewTermOut(BaseModel):
    """A word the reply showed for the first time, for the desktop chat's New words column."""

    lexeme: int
    sense: int
    sentence: int  # the first sentence it appears in: S1-05 saves it as the card's example
    lemma: str
    hint: str | None = None  # the noun class's hint, such as el
    gloss: str  # the meaning's first gloss


class MessageOut(BaseModel):
    id: UUID
    role: MessageRole
    body: str
    created_at: datetime
    # Partner messages only (S1-02). sentences and new_terms come once the reply is glossed
    gloss_status: GlossStatus | None = None
    sentences: list[SentenceOut] | None = None
    new_terms: list[NewTermOut] | None = None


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
