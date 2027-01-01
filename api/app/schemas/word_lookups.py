from pydantic import BaseModel, ConfigDict, Field


class WordLookupIn(BaseModel):
    """A bubble I opened: which sentence, which group and which word. The language comes from
    the sentence, never from here."""

    model_config = ConfigDict(extra='forbid')

    sentence_id: int
    segment: str = Field(pattern=r'^s\d+$')
    lexeme_id: int
