"""LOCAL-0704: saving a glossed reply in one transaction, and counting exposures."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss.dictionary import Lookup
from app.gloss.save import save_gloss
from app.models import Lexeme, LexemeExposure, LexemeSense, Message, Sentence, UserLanguage
from app.models.enums import MessageRole
from app.prompts.gloss import GlossAnswer, GlossGroup, GlossRequest, GlossSentence, GlossWord
from tests.factories import (
    make_conversation,
    make_lexeme,
    make_message,
    make_sense,
    make_user,
    make_user_language,
)
from tests.test_gloss_match import new, prepare
from tests.test_grouping import parse

# Eso es muy serio. Por favor.
FIRST = parse(
    ('Eso', 'PRON', 'nsubj', 3, 'ese'),
    ('es', 'AUX', 'cop', 3, 'ser'),
    ('muy', 'ADV', 'advmod', 3, 'mucho'),
    ('serio', 'ADJ', 'ROOT', None),
    ('.', 'PUNCT', 'punct', 3),
)
SECOND = parse(
    ('Por', 'ADP', 'advmod', None, 'por'), ('favor', 'NOUN', 'fixed', 0), ('.', 'PUNCT', 'punct', 0)
)


def answer(serio_sense: int | None = None) -> GlossAnswer:
    serio = (
        GlossWord(w=4, gloss='serious', sense=serio_sense)
        if serio_sense
        else GlossWord(w=4, gloss='serious', new_sense=new('serious'))
    )
    return GlossAnswer(
        sentences=[
            GlossSentence(
                position=1,
                translation="That's very serious.",
                words=[
                    GlossWord(w=1, gloss='that', new_sense=new('that')),
                    GlossWord(w=2, gloss='is', new_sense=new('be')),
                    GlossWord(w=3, gloss='very', new_sense=new('very')),
                    serio,
                ],
                groups=[
                    GlossGroup(words=[w], gloss=g)
                    for w, g in ((1, 'that'), (2, 'is'), (3, 'very'), (4, 'serious'))
                ],  # fmt: skip
            ),
            GlossSentence(
                position=2,
                translation='Please.',
                words=[
                    GlossWord(w=5, gloss='for', new_sense=new('for')),
                    GlossWord(w=6, gloss='favour', new_sense=new('favour')),
                ],
                groups=[GlossGroup(words=[5, 6], gloss='please')],
            ),
        ]
    )


async def setup(session: AsyncSession) -> tuple[UserLanguage, Message]:
    user = await make_user(session)
    user_language = await make_user_language(session, user)
    conversation = await make_conversation(session, user_language)
    message = await make_message(
        session, conversation, role=MessageRole.partner, body='Eso es muy serio. Por favor.'
    )
    return user_language, message


async def save(
    session: AsyncSession,
    user_language: UserLanguage,
    message: Message,
    lookup: Lookup,
    request: GlossRequest,
    glossed: GlossAnswer,
) -> bool:
    return await save_gloss(
        session,
        message_id=message.id,
        user_language_id=user_language.id,
        language_code='es',
        gloss_language='en',
        found_by='tagger',
        model='claude-test',
        prompt_version='gloss-v1',
        request=request,
        answer=glossed,
        lookup=lookup,
    )


async def count(session: AsyncSession, model: type) -> int:
    return await session.scalar(select(func.count()).select_from(model)) or 0


async def test_the_sample_reply_saves_two_sentences_in_order(session: AsyncSession) -> None:
    user_language, message = await setup(session)
    lookup, request = await prepare(session, FIRST, SECOND)

    assert await save(session, user_language, message, lookup, request, answer()) is True

    rows = list(
        await session.scalars(
            select(Sentence).where(Sentence.message_id == message.id).order_by(Sentence.position)
        )
    )
    assert [(r.position, r.text, r.translation) for r in rows] == [
        (0, 'Eso es muy serio .', "That's very serious."),
        (1, 'Por favor .', 'Please.'),
    ]
    assert all(r.user_language_id == user_language.id for r in rows)
    assert all((r.model, r.prompt_version) == ('claude-test', 'gloss-v1') for r in rows)
    assert [s['gloss'] for s in rows[0].segments] == ['that', 'is', 'very', 'serious']
    (please,) = rows[1].segments
    assert please['id'] == 's1' and please['gloss'] == 'please'
    assert 'lexeme' not in please  # a fixed expression has no dictionary entry yet
    assert [w['gloss'] for w in please['words']] == ['for', 'favour']
    assert 'reading' not in please['words'][0]  # stored without nulls


async def test_saving_twice_adds_no_rows_and_counts_no_exposures(session: AsyncSession) -> None:
    user_language, message = await setup(session)
    lookup, request = await prepare(session, FIRST, SECOND)
    await save(session, user_language, message, lookup, request, answer())
    before = [await count(session, m) for m in (Sentence, Lexeme, LexemeSense)]
    times = list(await session.scalars(select(LexemeExposure.times_seen)))

    lookup, request = await prepare(session, FIRST, SECOND)
    assert await save(session, user_language, message, lookup, request, answer()) is False

    assert [await count(session, m) for m in (Sentence, Lexeme, LexemeSense)] == before
    assert list(await session.scalars(select(LexemeExposure.times_seen))) == times


async def test_times_seen_goes_up_by_each_words_count(session: AsyncSession) -> None:
    user_language, message = await setup(session)
    serio = await make_lexeme(session, lemma='serio', upos='ADJ')
    sense = await make_sense(session, serio)
    seen = datetime(2026, 12, 1, tzinfo=UTC)
    session.add(LexemeExposure(user_language_id=user_language.id, lexeme_id=serio.id, times_seen=41,
                               first_seen_at=seen, last_seen_at=seen))  # fmt: skip
    # Corre, corre: one word seen twice
    twice = parse(
        ('Corre', 'VERB', 'ROOT', None, 'correr'),
        (',', 'PUNCT', 'punct', 0),
        ('corre', 'VERB', 'conj', 0, 'correr'),
    )
    lookup, request = await prepare(session, FIRST, twice)
    glossed = answer(serio_sense=sense.id)
    glossed.sentences[1] = GlossSentence(
        position=2,
        translation='Run, run.',
        words=[GlossWord(w=5, gloss='run', new_sense=new('run')),
               GlossWord(w=6, gloss='run', new_sense=new('run'))],
        groups=[GlossGroup(words=[5], gloss='run'), GlossGroup(words=[6], gloss='run')],
    )  # fmt: skip

    await save(session, user_language, message, lookup, request, glossed)

    exposures = {
        e.lexeme_id: e
        for e in await session.scalars(
            select(LexemeExposure).where(LexemeExposure.user_language_id == user_language.id)
        )
    }
    await session.refresh(exposures[serio.id])
    assert exposures[serio.id].times_seen == 42
    assert exposures[serio.id].first_seen_at == seen
    assert exposures[serio.id].last_seen_at > seen
    correr = await session.scalar(select(Lexeme.id).where(Lexeme.lemma == 'correr'))
    assert correr is not None and exposures[correr].times_seen == 2


async def test_new_terms_lists_only_the_first_time_words_in_order(session: AsyncSession) -> None:
    user_language, message = await setup(session)
    serio = await make_lexeme(session, lemma='serio', upos='ADJ')
    sense = await make_sense(session, serio)
    seen = datetime(2026, 12, 1, tzinfo=UTC)
    session.add(LexemeExposure(user_language_id=user_language.id, lexeme_id=serio.id, times_seen=3,
                               first_seen_at=seen, last_seen_at=seen))  # fmt: skip
    lookup, request = await prepare(session, FIRST, SECOND)

    await save(session, user_language, message, lookup, request, answer(serio_sense=sense.id))

    await session.refresh(message)
    assert message.new_terms is not None
    lemmas = [await session.scalar(select(Lexeme.lemma).where(Lexeme.id == t['lexeme']))
              for t in message.new_terms]  # fmt: skip
    assert lemmas == ['ese', 'ser', 'mucho', 'por', 'favor']
    assert all(isinstance(t['sense'], int) for t in message.new_terms)
