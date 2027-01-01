# Import every model here so Base.metadata knows them (Alembic reads it)
from app.models.base import Base
from app.models.cards import Card, Note
from app.models.chat import Conversation, Message
from app.models.corrections import Correction, CorrectionItem, GrammarPoint, MistakeType
from app.models.dictionary import (
    FormPattern,
    GrammarValue,
    Lexeme,
    LexemeForm,
    LexemePart,
    LexemeSense,
    SenseGloss,
)
from app.models.language import Language
from app.models.lookup import WordLookup
from app.models.review import ReviewLog
from app.models.sentence import LexemeExposure, Sentence, SentenceLexeme
from app.models.user import User, UserLanguage

__all__ = [
    'Base',
    'Card',
    'Conversation',
    'Correction',
    'CorrectionItem',
    'FormPattern',
    'GrammarPoint',
    'GrammarValue',
    'Language',
    'Lexeme',
    'LexemeExposure',
    'LexemeForm',
    'LexemePart',
    'LexemeSense',
    'Message',
    'MistakeType',
    'Note',
    'ReviewLog',
    'Sentence',
    'SentenceLexeme',
    'SenseGloss',
    'User',
    'UserLanguage',
    'WordLookup',
]
