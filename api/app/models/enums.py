from enum import StrEnum
from typing import Literal, get_args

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


class CorrectionOp(StrEnum):
    """What one correction item does to my text (S1-04)."""

    missing = 'missing'
    unnecessary = 'unnecessary'
    replaced = 'replaced'


correction_op = pg_enum(CorrectionOp, 'correction_op')


class GrammarPointSource(StrEnum):
    seed = 'seed'
    claude = 'claude'


grammar_point_source = pg_enum(GrammarPointSource, 'grammar_point_source')

# The 7 mistake types, the same in every language. The 0008 migration inserts them with these
# ids, in this order, and nothing else ever writes mistake_types. S3-01 builds on these codes.
MistakeCode = Literal[
    'form', 'agreement', 'word_choice', 'function_word', 'order', 'spelling', 'naturalness'
]
MISTAKE_CODES: tuple[MistakeCode, ...] = get_args(MistakeCode)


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


class ExerciseType(StrEnum):
    """How a review was asked (S2-01). inflect drills a form skill (S2-04), never a card."""

    flashcard = 'flashcard'
    choose = 'choose'
    choose_reverse = 'choose_reverse'
    match = 'match'
    build_to_english = 'build_to_english'
    build_to_target = 'build_to_target'
    fill_blank = 'fill_blank'
    type_answer = 'type_answer'
    inflect = 'inflect'


exercise_type = pg_enum(ExerciseType, 'exercise_type')
