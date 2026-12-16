from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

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
