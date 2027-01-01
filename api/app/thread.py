"""A thread's messages with their glosses (S1-02, LOCAL-0706): the messages, then one query for
every glossed sentence and one for every new word's details, never one query per message."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss.contract import Segment
from app.models import GrammarValue, Lexeme, LexemeSense, Message, SenseGloss, Sentence
from app.models.enums import GlossStatus
from app.schemas.conversations import MessageOut, NewTermOut, SentenceOut


async def thread_messages(
    session: AsyncSession, messages: Sequence[Message], gloss_language: str
) -> list[MessageOut]:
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
        )
        for m in messages
    ]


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
