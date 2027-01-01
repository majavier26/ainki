from enum import StrEnum

from sqlalchemy import Enum


class Cefr(StrEnum):
    A1 = 'A1'
    A2 = 'A2'
    B1 = 'B1'
    B2 = 'B2'
    C1 = 'C1'
    C2 = 'C2'


class TextDirection(StrEnum):
    ltr = 'ltr'
    rtl = 'rtl'


class GlossView(StrEnum):
    meaning = 'meaning'
    word_by_word = 'word_by_word'


def pg_enum(enum: type[StrEnum], name: str) -> Enum:
    # Store the values ('word_by_word'), not the member names
    return Enum(enum, name=name, values_callable=lambda e: [m.value for m in e])


cefr = pg_enum(Cefr, 'cefr')
text_direction = pg_enum(TextDirection, 'text_direction')
gloss_view = pg_enum(GlossView, 'gloss_view')


class LexemeKind(StrEnum):
    word = 'word'
    expression = 'expression'
    idiom = 'idiom'
    affix = 'affix'


lexeme_kind = pg_enum(LexemeKind, 'lexeme_kind')


class MessageRole(StrEnum):
    partner = 'partner'
    learner = 'learner'


message_role = pg_enum(MessageRole, 'message_role')


class GlossStatus(StrEnum):
    pending = 'pending'
    done = 'done'
    failed = 'failed'


gloss_status = pg_enum(GlossStatus, 'gloss_status')


class NoteSource(StrEnum):
    chat = 'chat'
    roleplay = 'roleplay'
    news = 'news'
    deck = 'deck'
    manual = 'manual'


class CardDirection(StrEnum):
    recognize = 'recognize'
    produce = 'produce'


class CardState(StrEnum):
    new = 'new'
    learning = 'learning'
    review = 'review'
    relearning = 'relearning'


note_source = pg_enum(NoteSource, 'note_source')
card_direction = pg_enum(CardDirection, 'card_direction')
card_state = pg_enum(CardState, 'card_state')
