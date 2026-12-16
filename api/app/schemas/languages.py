from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Cefr, GlossView, TextDirection


class LanguageOut(BaseModel):
    code: str
    name: str
    latin_script: bool
    direction: TextDirection


class UserLanguageOut(BaseModel):
    id: UUID
    language_code: str
    language_name: str
    level: Cefr
    gloss_view: GlossView
    target_retention: float
    is_current: bool


class UserLanguageCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    language_code: str
    level: Cefr


class UserLanguageUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    level: Cefr | None = None
    gloss_view: GlossView | None = None
    target_retention: float | None = Field(default=None, ge=0.70, le=0.97)
