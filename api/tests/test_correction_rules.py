"""LOCAL-0907: each item is tagged with an offered rule, or a new one Claude names, saved as
active at once (Q11). And the rule cut-off that keeps the prompt short."""

import json
import logging
import uuid
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.corrections import RULE_CUTOFF
from app.db import SessionFactory
from app.models import Conversation, Correction, GrammarPoint, Message
from app.models.enums import GrammarPointSource
from app.prompts.correction import Change, CorrectionAnswer
from app.settings import Settings
from tests.factories import make_message
from tests.fakes import FakeLLM
from tests.test_corrections import (
    items_of,
    learner_message,
    rule_id,
    run,
)

ARTICLES_RULE = "An article agrees with its noun's gender and number: el problema"
INFINITIVE_RULE = 'After querer with the same subject, use the infinitive, not que + verb'


def replaced(first: int, last: int, replacement: str, **fields: Any) -> Change:
    return Change.model_validate(
        {
            'operation': 'replaced',
            'first': first,
            'last': last,
            'replacement': replacement,
            'type': 'form',
            'note': 'A note.',
            **fields,
        }
    )


def answer(*changes: Change) -> CorrectionAnswer:
    return CorrectionAnswer(natural=False, changes=list(changes))


async def next_message(session: AsyncSession, after: uuid.UUID, body: str) -> uuid.UUID:
    """Another message of mine in the same chat, committed like the first."""
    first = await session.get(Message, after)
    assert first is not None
    conversation = await session.get(Conversation, first.conversation_id)
    assert conversation is not None
    message = await make_message(session, conversation, body=body)
    message_id = message.id
    await session.commit()
    return message_id


async def points_count(session: AsyncSession) -> int | None:
    return await session.scalar(select(func.count()).select_from(GrammarPoint))


async def test_an_offered_rule_is_saved_and_nothing_is_created(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    before = await points_count(session)
    llm.answer(answer(replaced(3, 4, 'visitar', rule=await rule_id(session, INFINITIVE_RULE))))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    assert item.grammar_point_id == await rule_id(session, INFINITIVE_RULE)
    assert await points_count(session) == before


async def test_a_new_rule_under_an_offered_topic_creates_one_rule(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'La Kioto es bonita.')
    articles = await rule_id(session, 'Articles', topic=True)
    before = await points_count(session)
    new_rule = {'topic': articles, 'name': 'City names take no article'}
    llm.answer(answer(replaced(1, 2, 'Kioto', type='function_word', new_rule=new_rule)))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    rule = await session.get(GrammarPoint, item.grammar_point_id)
    assert rule is not None
    assert (rule.name, rule.parent_id, rule.mistake_type_id) == (
        'City names take no article',
        articles,
        4,  # function_word: the change's type
    )
    assert rule.source == GrammarPointSource.claude
    assert (rule.model, rule.prompt_version) == ('claude-haiku-5-5', 'correction-v1')
    assert await points_count(session) == (before or 0) + 1


async def test_a_new_topic_creates_the_topic_and_its_rule(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'Yo soy cansado.')
    new_rule = {'topic_name': 'States', 'name': 'Use estar for how someone feels'}
    llm.answer(answer(replaced(2, 2, 'estoy', type='word_choice', new_rule=new_rule)))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    rule = await session.get(GrammarPoint, item.grammar_point_id)
    assert rule is not None and rule.parent_id is not None
    topic = await session.get(GrammarPoint, rule.parent_id)
    assert topic is not None
    assert topic.name == 'States'
    assert topic.parent_id is None and topic.mistake_type_id is None
    for point in (topic, rule):
        assert point.source == GrammarPointSource.claude
        assert (point.model, point.prompt_version) == ('claude-haiku-5-5', 'correction-v1')


async def test_a_new_topic_named_by_two_changes_is_created_once(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    before = await points_count(session)
    llm.answer(
        answer(
            replaced(
                1,
                1,
                'Quiero',
                type='naturalness',
                new_rule={'topic_name': 'Subject pronouns', 'name': 'Leave out yo'},
            ),
            replaced(
                3,
                4,
                'visitar',
                new_rule={'topic_name': 'subject PRONOUNS', 'name': 'LEAVE OUT YO'},
            ),
        )
    )

    await run(message, llm, settings, session_factory)

    first, second = await items_of(session, message)
    assert first.grammar_point_id == second.grammar_point_id  # the same rule, in any case
    assert await points_count(session) == (before or 0) + 2  # one topic, one rule


async def test_a_new_rule_named_like_an_existing_one_reuses_it(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'La problema es grande.')
    articles = await rule_id(session, 'Articles', topic=True)
    before = await points_count(session)
    new_rule = {'topic': articles, 'name': ARTICLES_RULE.upper()}
    llm.answer(answer(replaced(1, 1, 'El', type='agreement', new_rule=new_rule)))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    assert item.grammar_point_id == await rule_id(session, ARTICLES_RULE)
    assert await points_count(session) == before


async def test_a_new_topic_shows_in_the_next_prompt(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    new_rule = {'topic_name': 'Subject pronouns', 'name': 'Leave out yo'}
    llm.answer(answer(replaced(1, 2, 'Quiero', type='naturalness', new_rule=new_rule)))
    await run(message, llm, settings, session_factory)
    following = await next_message(session, message, 'Yo quiero café.')
    llm.answer(CorrectionAnswer(natural=True))

    await run(following, llm, settings, session_factory)

    topics = {t['name']: t for t in json.loads(llm.calls[-1]['messages'][0]['content'])['topics']}
    (rule,) = topics['Subject pronouns']['rules']
    assert (rule['name'], rule['type']) == ('Leave out yo', 'naturalness')


async def test_past_the_cutoff_only_topics_i_used_keep_their_rules(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # An earlier correction of mine used a Subjunctive triggers rule
    earlier = await learner_message(session)
    llm.answer(answer(replaced(3, 4, 'visitar', rule=await rule_id(session, INFINITIVE_RULE))))
    await run(earlier, llm, settings, session_factory)
    # Enough rules to pass the cut-off, under a topic I never used
    big = GrammarPoint(language_code='es', name='Big topic', source=GrammarPointSource.seed)
    session.add(big)
    await session.flush()
    session.add_all(
        GrammarPoint(
            language_code='es',
            parent_id=big.id,
            name=f'Rule {n}',
            mistake_type_id=1,
            source=GrammarPointSource.seed,
        )
        for n in range(RULE_CUTOFF)
    )
    await session.commit()
    following_id = await next_message(session, earlier, 'Yo quiero que visito Osaka.')
    llm.answer(CorrectionAnswer(natural=True))

    with caplog.at_level(logging.INFO, logger='app.corrections'):
        await run(following_id, llm, settings, session_factory)

    topics = {t['name']: t for t in json.loads(llm.calls[-1]['messages'][0]['content'])['topics']}
    assert 'rules' not in topics['Big topic']
    assert 'rules' not in topics['Articles']
    assert INFINITIVE_RULE in [r['name'] for r in topics['Subjunctive triggers']['rules']]
    assert 'past the cut-off' in caplog.text


async def test_the_configured_model_and_version_are_recorded_everywhere(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    configured = settings.model_copy(update={'correction_model': 'claude-test-correction'})
    message = await learner_message(session)
    new_rule = {'topic_name': 'Subject pronouns', 'name': 'Leave out yo'}
    llm.answer(answer(replaced(1, 2, 'Quiero', type='naturalness', new_rule=new_rule)))

    await run(message, llm, configured, session_factory)

    assert llm.calls[-1]['model'] == 'claude-test-correction'
    correction = await session.get(Correction, message)
    assert correction is not None
    assert (correction.model, correction.prompt_version) == (
        'claude-test-correction',
        'correction-v1',
    )
    (item,) = await items_of(session, message)
    rule = await session.get(GrammarPoint, item.grammar_point_id)
    assert rule is not None and rule.parent_id is not None
    topic = await session.get(GrammarPoint, rule.parent_id)
    assert topic is not None
    for point in (rule, topic):
        assert (point.model, point.prompt_version) == ('claude-test-correction', 'correction-v1')
