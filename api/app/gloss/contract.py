import unicodedata
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

Nfc = Annotated[str, AfterValidator(lambda s: unicodedata.normalize('NFC', s))]
Feats = dict[str, str]  # Universal Dependencies, e.g. {'Case': 'Acc'}


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')  # rejects keys Claude invents


class Morph(Strict):
    form: Nfc
    gloss: Nfc
    lexeme: int | None = None
    slot: int | None = None


class Word(Strict):
    start: int = Field(ge=0)  # UTF-16 units, like JavaScript's text.slice()
    end: int
    gloss: Nfc
    lexeme: int | None = None
    sense: int | None = None
    reading: Nfc | None = None
    feats: Feats = Field(default_factory=dict)
    morphs: list[Morph] | None = None


class Segment(Strict):
    id: str = Field(pattern=r'^s\d+$')
    gloss: Nfc
    lexeme: int | None = None  # set only when the group is an idiom or expression
    sense: int | None = None
    feats: Feats = Field(default_factory=dict)
    words: list[Word] = Field(min_length=1)


def utf16_len(text: str) -> int:
    return len(text.encode('utf-16-le')) // 2


class GlossedSentence(Strict):
    text: str
    translation: Nfc
    segments: list[Segment]

    @model_validator(mode='after')
    def check_positions(self) -> 'GlossedSentence':
        # Positions were counted on this exact text, so normalise before glossing, never after
        if not unicodedata.is_normalized('NFC', self.text):
            raise ValueError('text must be NFC before it is glossed')
        ids = [s.id for s in self.segments]
        if len(ids) != len(set(ids)):
            raise ValueError('segment ids must be unique')
        words = sorted((w for s in self.segments for w in s.words), key=lambda w: w.start)
        limit, last_end = utf16_len(self.text), 0
        for w in words:
            if w.start < last_end or w.end <= w.start or w.end > limit:
                raise ValueError(
                    f'word at {w.start}-{w.end} overlaps another or runs past the text'
                )
            last_end = w.end
        return self
