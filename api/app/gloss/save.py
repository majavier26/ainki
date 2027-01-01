"""Step 6 of the gloss job (LOCAL-0704): save a checked answer in one transaction.

1. Lock the message; if it already has sentences, the job ran before: stop.
2. Match the words, creating new lexemes, meanings and glosses (LOCAL-0703).
3. One sentences row per sentence, in order. Chat sentences are private, so they get no
   sentence_lexemes rows: lexeme_exposures counts them instead.
4. Upsert lexeme_exposures: times_seen goes up by each word's count in the message.
5. messages.new_terms: the words seen for the first time, in the order they appear.

The caller owns the transaction, and rolls it back if anything here raises (a contract
ValidationError counts as a gloss failure). Both outcomes set gloss_status = done."""

import uuid
from typing import Any, Literal

from sqlalchemy import exists, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss.contract import GlossedSentence
from app.gloss.dictionary import Lookup, build_sentences, match_words
from app.models import LexemeExposure, Message, Sentence
from app.models.enums import GlossStatus
from app.prompts.gloss import GlossAnswer, GlossRequest


async def already_glossed(session: AsyncSession, message_id: uuid.UUID) -> bool:
    """Locks the message row, so two jobs for one message save one after the other, and says
    whether it already has sentences."""
    await session.execute(select(Message.id).where(Message.id == message_id).with_for_update())
    return bool(await session.scalar(select(exists().where(Sentence.message_id == message_id))))


async def save_gloss(
    session: AsyncSession,
    *,
    message_id: uuid.UUID,
    user_language_id: uuid.UUID,
    language_code: str,
    gloss_language: str,
    found_by: Literal['tagger', 'claude'],
    model: str,
    prompt_version: str,
    request: GlossRequest,
    answer: GlossAnswer,
    lookup: Lookup,
) -> bool:
    """Saves the glossed reply. False when it was already saved, and only its status is set."""
    if await already_glossed(session, message_id):
        await set_gloss_status(session, message_id, GlossStatus.done)
        return False
    matches = await match_words(
        session,
        language_code=language_code,
        gloss_language=gloss_language,
        found_by=found_by,
        model=model,
        prompt_version=prompt_version,
        request=request,
        answer=answer,
        lookup=lookup,
    )
    sentences = build_sentences(request, answer, matches, lookup)
    session.add_all(
        Sentence(
            language_code=language_code,
            text=sentence.text,
            translation=sentence.translation,
            segments=[s.model_dump(exclude_none=True) for s in sentence.segments],
            message_id=message_id,
            user_language_id=user_language_id,
            position=position,
            model=model,
            prompt_version=prompt_version,
        )
        for position, sentence in enumerate(sentences)
    )
    await session.flush()
    new_terms = await _count_exposures(session, user_language_id, sentences)
    message = await session.get(Message, message_id)
    assert message is not None
    message.new_terms = new_terms
    message.gloss_status = GlossStatus.done
    await session.flush()
    return True


async def set_gloss_status(
    session: AsyncSession, message_id: uuid.UUID, status: GlossStatus
) -> None:
    await session.execute(
        update(Message).where(Message.id == message_id).values(gloss_status=status)
    )


async def _count_exposures(
    session: AsyncSession, user_language_id: uuid.UUID, sentences: list[GlossedSentence]
) -> list[dict[str, Any]]:
    """Counts every word shown, and returns the ones seen for the first time, in order."""
    counts: dict[int, int] = {}
    first_sense: dict[int, int | None] = {}
    for sentence in sentences:
        for segment in sentence.segments:
            for word in segment.words:
                if word.lexeme is None:
                    continue
                counts[word.lexeme] = counts.get(word.lexeme, 0) + 1
                first_sense.setdefault(word.lexeme, word.sense)
    if not counts:
        return []
    seen_before = set(
        await session.scalars(
            select(LexemeExposure.lexeme_id).where(
                LexemeExposure.user_language_id == user_language_id,
                LexemeExposure.lexeme_id.in_(counts),
            )
        )
    )
    now = func.now()
    statement = insert(LexemeExposure).values(
        [
            {
                'user_language_id': user_language_id,
                'lexeme_id': lexeme,
                'times_seen': times,
                'first_seen_at': now,
                'last_seen_at': now,
            }
            for lexeme, times in counts.items()
        ]
    )
    await session.execute(
        statement.on_conflict_do_update(
            index_elements=[LexemeExposure.user_language_id, LexemeExposure.lexeme_id],
            set_={
                'times_seen': LexemeExposure.times_seen + statement.excluded.times_seen,
                'last_seen_at': statement.excluded.last_seen_at,
            },
        )
    )
    return [
        {'lexeme': lexeme, 'sense': first_sense[lexeme]}
        for lexeme in counts
        if lexeme not in seen_before
    ]
