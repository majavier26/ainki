"""Step 3 and 5 of the gloss job (LOCAL-0703): look words up in the dictionary before the call,
match the answer to lexemes and meanings after it, create what's new, and build the contract's
GlossedSentence for each sentence.

Everything here runs inside the job's transaction (LOCAL-0704) and never commits."""

import logging
from dataclasses import dataclass, field
from typing import Literal

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss.contract import GlossedSentence, Segment, Word
from app.gloss.grouping import is_word, utf16_offset
from app.gloss.tagging import Token
from app.models import GrammarValue, Lexeme, LexemeSense, SenseGloss
from app.models.enums import LexemeKind
from app.prompts.gloss import (
    GlossAnswer,
    GlossRequest,
    KnownLexeme,
    KnownSense,
    SentenceToGloss,
    lookup_upos,
)

log = logging.getLogger(__name__)

Key = tuple[
    str, str, int | None
]  # (lemma, upos as looked up, noun_class_id), as lexemes is unique on


@dataclass
class Lookup:
    """What the dictionary knew before the call."""

    noun_classes: dict[str, int]  # Gender ud_value → grammar_values.id
    lexemes: dict[Key, int] = field(default_factory=dict)  # key → lexeme id
    sense_lexeme: dict[int, int] = field(default_factory=dict)  # sense id → its lexeme id
    readings: dict[int, str | None] = field(default_factory=dict)  # lexeme id → reading
    known: list[KnownLexeme] = field(default_factory=list)  # what the prompt offers

    def key(self, token: Token, lemma: str | None = None) -> Key:
        noun_class = None
        if token.upos == 'NOUN':
            noun_class = self.noun_classes.get(token.feats.get('Gender', ''))
        return (lemma or token.lemma, lookup_upos(token.upos), noun_class)


@dataclass(frozen=True)
class Match:
    lexeme: int
    sense: int


async def look_up(
    session: AsyncSession,
    *,
    language_code: str,
    gloss_language: str,
    sentences: list[SentenceToGloss],
) -> Lookup:
    """One query for every distinct word in the reply, with its senses and glosses in order."""
    rows = await session.execute(
        select(GrammarValue.ud_value, GrammarValue.id).where(
            GrammarValue.language_code == language_code, GrammarValue.feature == 'Gender'
        )
    )
    lookup = Lookup(noun_classes={ud: id_ for ud, id_ in rows.all()})
    keys = {
        lookup.key(token)
        for sentence in sentences
        for token in sentence.tagged.tokens
        if is_word(token)
    }
    if not keys:
        return lookup
    result = await session.execute(
        select(Lexeme, LexemeSense.id, SenseGloss.term)
        .outerjoin(LexemeSense, LexemeSense.lexeme_id == Lexeme.id)
        .outerjoin(
            SenseGloss,
            and_(
                SenseGloss.sense_id == LexemeSense.id, SenseGloss.gloss_language == gloss_language
            ),
        )
        .where(Lexeme.language_code == language_code, or_(*(_matches(key) for key in keys)))
        .order_by(Lexeme.id, LexemeSense.sense_order, SenseGloss.position)
    )
    known: dict[int, KnownLexeme] = {}
    for lexeme, sense_id, term in result.all():
        lookup.lexemes[(lexeme.lemma, lexeme.upos, lexeme.noun_class_id)] = lexeme.id
        lookup.readings[lexeme.id] = lexeme.reading
        entry = known.setdefault(lexeme.id, KnownLexeme(lexeme.lemma, lexeme.upos, []))
        if sense_id is None:
            continue
        lookup.sense_lexeme[sense_id] = lexeme.id
        if not entry.senses or entry.senses[-1].sense != sense_id:
            entry.senses.append(KnownSense(sense_id, []))
        if term is not None:
            entry.senses[-1].glosses.append(term)
    lookup.known = list(known.values())
    return lookup


def _matches(key: Key) -> ColumnElement[bool]:
    lemma, upos, noun_class = key
    noun_class_matches = (
        Lexeme.noun_class_id.is_(None) if noun_class is None else Lexeme.noun_class_id == noun_class
    )
    return and_(Lexeme.lemma == lemma, Lexeme.upos == upos, noun_class_matches)


async def match_words(
    session: AsyncSession,
    *,
    language_code: str,
    gloss_language: str,
    found_by: Literal['tagger', 'claude'],
    model: str,
    prompt_version: str,
    request: GlossRequest,
    answer: GlossAnswer,
    lookup: Lookup,
) -> dict[int, Match]:
    """Each word number's lexeme and meaning: reused when the answer picked an offered sense,
    created when it wrote a new one. Two words with the same lexeme and the same new glosses
    share one new meaning."""
    matches: dict[int, Match] = {}
    new_senses: dict[tuple[int, tuple[str, ...]], int] = {}
    for sentence in answer.sentences:
        for word in sentence.words:
            token = request.words[word.w].token
            if word.sense is not None:
                matches[word.w] = Match(lookup.sense_lexeme[word.sense], word.sense)
                continue
            assert word.new_sense is not None  # checked by check_answer
            fixed = word.lemma.strip() if word.lemma and word.lemma.strip() != token.lemma else None
            if fixed:
                log.info(
                    'lemma_fix',
                    extra={
                        'event': 'lemma_fix',
                        'tagger_lemma': token.lemma,
                        'model_lemma': fixed,
                        'language': language_code,
                    },
                )
            key = lookup.key(token, fixed)
            lexeme_id = lookup.lexemes.get(key)
            if lexeme_id is None:
                lexeme_id = await _lexeme(session, language_code, key, found_by)
                lookup.lexemes[key] = lexeme_id
                lookup.readings[lexeme_id] = None
            glosses = _unique(word.new_sense.glosses)
            shared = new_senses.get((lexeme_id, glosses))
            if shared is None:
                shared = await _sense(
                    session, lexeme_id, glosses, gloss_language, model, prompt_version
                )
                new_senses[(lexeme_id, glosses)] = shared
            matches[word.w] = Match(lexeme_id, shared)
    return matches


def _unique(glosses: list[str]) -> tuple[str, ...]:
    """Stripped, in order, without repeats that differ only in case (the unique index is on
    lower(term))."""
    seen: set[str] = set()
    kept: list[str] = []
    for gloss in (g.strip() for g in glosses):
        if gloss.lower() not in seen:
            seen.add(gloss.lower())
            kept.append(gloss)
    return tuple(kept)


async def _lexeme(
    session: AsyncSession, language_code: str, key: Key, found_by: Literal['tagger', 'claude']
) -> int:
    """Inserts the lexeme unless another job just did, then selects it."""
    lemma, upos, noun_class = key
    await session.execute(
        insert(Lexeme)
        .values(
            language_code=language_code,
            lemma=lemma,
            upos=upos,
            noun_class_id=noun_class,
            feats=None,
            kind=LexemeKind.word,
            found_by=found_by,
        )
        .on_conflict_do_nothing()
    )
    lexeme_id = await session.scalar(
        select(Lexeme.id).where(_matches(key), Lexeme.language_code == language_code)
    )
    assert lexeme_id is not None
    return lexeme_id


async def _sense(
    session: AsyncSession,
    lexeme_id: int,
    glosses: tuple[str, ...],
    gloss_language: str,
    model: str,
    prompt_version: str,
) -> int:
    """A new meaning with the next sense_order. The lexeme row is locked first, so two jobs
    can't pick the same number."""
    await session.execute(select(Lexeme.id).where(Lexeme.id == lexeme_id).with_for_update())
    last = await session.scalar(
        select(func.max(LexemeSense.sense_order)).where(LexemeSense.lexeme_id == lexeme_id)
    )
    sense = LexemeSense(
        lexeme_id=lexeme_id,
        sense_order=(last or 0) + 1,
        model=model,
        prompt_version=prompt_version,
    )
    session.add(sense)
    await session.flush()
    session.add_all(
        SenseGloss(sense_id=sense.id, gloss_language=gloss_language, position=position, term=term)
        for position, term in enumerate(glosses, start=1)
    )
    await session.flush()
    return sense.id


def build_sentences(
    request: GlossRequest, answer: GlossAnswer, matches: dict[int, Match], lookup: Lookup
) -> list[GlossedSentence]:
    """One GlossedSentence per sentence, in order. Raises ValidationError if one breaks the
    contract, which counts as a gloss failure."""
    glossed: list[GlossedSentence] = []
    for sentence in sorted(answer.sentences, key=lambda s: s.position):
        text = request.sentences[sentence.position - 1].tagged.text
        words = {word.w: word for word in sentence.words}
        segments: list[Segment] = []
        for n, group in enumerate(sorted(sentence.groups, key=lambda g: min(g.words)), start=1):
            segment_words: list[Word] = []
            for w in sorted(group.words):
                token = request.words[w].token
                match = matches[w]
                segment_words.append(
                    Word(
                        start=utf16_offset(text, token.start),
                        end=utf16_offset(text, token.end),
                        gloss=words[w].gloss,
                        lexeme=match.lexeme,
                        sense=match.sense,
                        reading=lookup.readings.get(match.lexeme),
                        feats=token.feats,
                    )
                )
            segments.append(Segment(id=f's{n}', gloss=group.gloss, words=segment_words))
        glossed.append(
            GlossedSentence(text=text, translation=sentence.translation, segments=segments)
        )
    return glossed
