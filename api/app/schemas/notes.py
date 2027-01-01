from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CreateWordNote(BaseModel):
    """Save a word I tapped, with the meaning it had there. The server works out the rest."""

    model_config = ConfigDict(extra='forbid')

    sentence_id: int
    lexeme_id: int
    sense_id: int


class NoteOut(BaseModel):
    id: UUID
    front: str
    back: str
    reading: str | None = None
