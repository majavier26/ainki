"""A thread's messages with their glosses (S1-02, LOCAL-0706; S1-03): the messages, then one
query for every glossed sentence, one for every new word's details, and one for every meaning
the sentences point at (with whether I saved it, S1-05), never one query per message."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.gloss.contract import Segment
from app.models import (
    Correction,
    CorrectionItem,
    GrammarPoint,
    GrammarValue,
    Lexeme,
    LexemeSense,
    Message,
    Note,
    SenseGloss,
    Sentence,
)
from app.models.enums import MISTAKE_CODES, GlossStatus, MessageRole
from app.schemas.conversations import (
    CorrectionItemOut,
    CorrectionOut,
    MessageOut,
    NewTermOut,
    SenseOut,
    SentenceOut,
)


async def thread_messages(
    session: AsyncSession,
    messages: Sequence[Message],
    gloss_language: str,
    user_language_id: UUID,
) -> tuple[list[MessageOut], list[SenseOut]]:
    """The messages as the thread sends them, and every meaning their sentences point at."""
    glossed = [m.id for m in messages if m.gloss_status == GlossStatus.done]
    sentences: dict[UUID, list[Sentence]] = {id_: [] for id_ in glossed}
    if glossed:
        for sentence in await session.scalars(
            select(Sentence)
            .where(Sentence.message_id.in_(glossed))
            .order_by(Sentence.message_id, Sentence.position)
        ):
            assert sentence.message_id is not None
            sentences[sentence.message_id].append(sentence)
    senses = {
        term['sense']
        for m in messages
        if m.gloss_status == GlossStatus.done
        for term in m.new_terms or []
        if term.get('sense') is not None
    }
    details = await _term_details(session, senses, gloss_language)
    corrections = await message_corrections(
        session, [m.id for m in messages if m.role == MessageRole.learner]
    )
    used = await thread_senses(
        session,
        [s for rows in sentences.values() for s in rows],
        gloss_language,
        user_language_id,
    )
    return [
        MessageOut(
            id=m.id,
            role=m.role,
            body=m.body,
            created_at=m.created_at,
            gloss_status=m.gloss_status,
            sentences=[_sentence_out(s) for s in sentences[m.id]] if m.id in sentences else None,
            new_terms=_new_terms(m, sentences.get(m.id, []), details)
            if m.gloss_status == GlossStatus.done
            else None,
            correction=corrections.get(m.id),
        )
        for m in messages
    ], used


async def message_corrections(
    session: AsyncSession, message_ids: Sequence[UUID]
) -> dict[UUID, CorrectionOut]:
    """Each learner message's correction with its items and their rules' names (S1-04), in one
    query for all the messages."""
    if not message_ids:
        return {}
    rule = aliased(GrammarPoint)
    topic = aliased(GrammarPoint)
    rows = await session.execute(
        select(Correction, CorrectionItem, rule.name, topic.name)
        .join(CorrectionItem, CorrectionItem.correction_id == Correction.message_id)
        .outerjoin(rule, rule.id == CorrectionItem.grammar_point_id)
        .outerjoin(topic, topic.id == rule.parent_id)
        .where(Correction.message_id.in_(message_ids))
        .order_by(Correction.message_id, CorrectionItem.position)
    )
    out: dict[UUID, CorrectionOut] = {}
    for correction, item, rule_name, topic_name in rows.all():
        entry = out.get(correction.message_id)
        if entry is None:
            entry = out[correction.message_id] = CorrectionOut(
                better=correction.better, items=[], explained=correction.explained_at is not None
            )
        entry.items.append(
            CorrectionItemOut(
                operation=item.operation,
                start=item.start,
                end=item.end,
                better_start=item.better_start,
                better_end=item.better_end,
                original=item.original,
                replacement=item.replacement,
                mistake_type=MISTAKE_CODES[item.mistake_type_id - 1],
                topic=topic_name,
                rule=rule_name,
                note=item.note,
            )
        )
    return out


async def thread_senses(
    session: AsyncSession,
    sentences: Sequence[Sentence],
    gloss_language: str,
    user_language_id: UUID,
) -> list[SenseOut]:
    """Every sense the sentences' words and idiom groups point at, each once, with its glosses
    in the learner's gloss language in order, and whether I have a live note for it."""
    ids = {
        sense
        for sentence in sentences
        for segment in sentence.segments
        for sense in [segment.get('sense'), *(w.get('sense') for w in segment['words'])]
        if sense is not None
    }
    if not ids:
        return []
    rows = await session.execute(
        select(LexemeSense, Lexeme, GrammarValue.hint, SenseGloss.term, Note.id.is_not(None))
        .join(Lexeme, Lexeme.id == LexemeSense.lexeme_id)
        .outerjoin(GrammarValue, GrammarValue.id == Lexeme.noun_class_id)
        # At most one live word note per language, word and meaning: no extra rows
        .outerjoin(
            Note,
            and_(
                Note.user_language_id == user_language_id,
                Note.lexeme_id == LexemeSense.lexeme_id,
                Note.sense_id == LexemeSense.id,
                Note.deleted_at.is_(None),
            ),
        )
        .outerjoin(
            SenseGloss,
            and_(
                SenseGloss.sense_id == LexemeSense.id, SenseGloss.gloss_language == gloss_language
            ),
        )
        .where(LexemeSense.id.in_(ids))
        .order_by(LexemeSense.id, SenseGloss.position)
    )
    out: dict[int, SenseOut] = {}
    for sense, lexeme, hint, term, saved in rows.all():
        entry = out.get(sense.id)
        if entry is None:
            entry = out[sense.id] = SenseOut(
                id=sense.id,
                lexeme_id=lexeme.id,
                lemma=lexeme.lemma,
                upos=lexeme.upos,
                noun_class_hint=hint,
                reading=lexeme.reading,
                literal=sense.literal,
                glosses=[],
                saved=saved,
            )
        if term is not None:
            entry.glosses.append(term)
    return list(out.values())


def _sentence_out(sentence: Sentence) -> SentenceOut:
    return SentenceOut(
        id=sentence.id,
        language_code=sentence.language_code,
        text=sentence.text,
        translation=sentence.translation,
        segments=[Segment.model_validate(s) for s in sentence.segments],
        position=sentence.position,
    )


async def _term_details(
    session: AsyncSession, senses: set[int], gloss_language: str
) -> dict[int, tuple[str, str | None, str]]:
    """sense id → (lemma, noun class hint, first gloss)."""
    if not senses:
        return {}
    rows = await session.execute(
        select(LexemeSense.id, Lexeme.lemma, GrammarValue.hint, SenseGloss.term)
        .join(Lexeme, Lexeme.id == LexemeSense.lexeme_id)
        .outerjoin(GrammarValue, GrammarValue.id == Lexeme.noun_class_id)
        .join(
            SenseGloss,
            and_(
                SenseGloss.sense_id == LexemeSense.id,
                SenseGloss.gloss_language == gloss_language,
                SenseGloss.position == 1,
            ),
        )
        .where(LexemeSense.id.in_(senses))
    )
    return {sense: (lemma, hint, gloss) for sense, lemma, hint, gloss in rows.all()}


def _new_terms(
    message: Message,
    sentences: list[Sentence],
    details: dict[int, tuple[str, str | None, str]],
) -> list[NewTermOut]:
    terms: list[NewTermOut] = []
    for term in message.new_terms or []:
        lexeme, sense = term.get('lexeme'), term.get('sense')
        if lexeme is None or sense is None or sense not in details:
            continue
        first = next((s.id for s in sentences if _uses(s, lexeme)), None)
        if first is None:
            continue
        lemma, hint, gloss = details[sense]
        terms.append(
            NewTermOut(
                lexeme=lexeme, sense=sense, sentence=first, lemma=lemma, hint=hint, gloss=gloss
            )
        )
    return terms


def _uses(sentence: Sentence, lexeme: int) -> bool:
    return any(
        word.get('lexeme') == lexeme for segment in sentence.segments for word in segment['words']
    )
