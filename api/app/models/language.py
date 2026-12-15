from sqlalchemy import Text, false
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import TextDirection, text_direction


class Language(Base):
    """A reference list keyed by BCP 47 code."""

    __tablename__ = 'languages'

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    # When false, glosses and cards show each word's reading
    latin_script: Mapped[bool]
    direction: Mapped[TextDirection] = mapped_column(text_direction, server_default='ltr')
    # When true, sentences fill each word's morphs (Turkish)
    split_words: Mapped[bool] = mapped_column(server_default=false())
    # When true, words get form tables and form drills
    shows_paradigms: Mapped[bool] = mapped_column(server_default=false())
