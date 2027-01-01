"""LOCAL-0904: a correction that changes a verb form is logged as form evidence for S2-04."""

import json
import logging

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionFactory
from app.form_evidence import joined_feats, matching_pattern
from app.models import Conversation, FormPattern, Message
from app.settings import Settings
from tests.fakes import FakeLLM
from tests.test_corrections import learner_message, recorded, run


def evidence_lines(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == 'app.form_evidence']


async def test_decia_to_dijera_logs_the_imperfect_subjunctive(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await learner_message(session, 'Si yo decía la verdad, ella se enojaría.')
    llm.answer(await recorded(session, 'si_decia'))
    found = await session.get(Message, message)
    assert found is not None
    conversation = await session.get(Conversation, found.conversation_id)
    assert conversation is not None
    user_language_id = conversation.user_language_id
    pattern = await session.scalar(
        select(FormPattern.id).where(
            FormPattern.language_code == 'es', FormPattern.label == 'Imperfect subjunctive'
        )
    )

    with caplog.at_level(logging.INFO, logger='app.form_evidence'):
        await run(message, llm, settings, session_factory)

    (line,) = evidence_lines(caplog)
    assert line.levelno == logging.INFO
    fields = json.loads(line.getMessage().removeprefix('form_evidence '))
    assert fields == {
        'event': 'form_evidence',
        'reason': 'correction',
        'user_language_id': str(user_language_id),
        'message_id': str(message),
        'lemma': 'decir',
        'wrote': 'decía',
        'needed': 'dijera',
        'feats': 'Mood=Sub|Number=Sing|Person=3|Tense=Imp|VerbForm=Fin',
        'form_pattern_id': pattern,
    }
    assert line.__dict__['form_pattern_id'] == pattern


async def test_la_to_el_logs_nothing(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await learner_message(session, 'La problema es grande.')
    llm.answer(await recorded(session, 'la_problema'))

    with caplog.at_level(logging.INFO, logger='app.form_evidence'):
        await run(message, llm, settings, session_factory)

    assert evidence_lines(caplog) == []  # an article, not a verb


async def test_a_natural_message_logs_nothing(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    message = await learner_message(session, 'Quiero visitar Kioto y Tokio.')
    llm.answer(await recorded(session, 'natural'))

    with caplog.at_level(logging.INFO, logger='app.form_evidence'):
        await run(message, llm, settings, session_factory)

    assert evidence_lines(caplog) == []


def pattern(id_: int, **feats: str) -> FormPattern:
    return FormPattern(id=id_, feats=feats)


def test_a_pattern_matches_only_when_it_is_the_one_contained() -> None:
    feats = {'Mood': 'Sub', 'Tense': 'Imp', 'Person': '3'}
    assert (
        matching_pattern(feats, [pattern(1, Mood='Sub', Tense='Imp'), pattern(2, Mood='Ind')]) == 1
    )
    assert matching_pattern(feats, [pattern(1, Mood='Ind', Tense='Imp')]) is None
    # Several contained: no one pattern to name
    assert matching_pattern(feats, [pattern(1, Mood='Sub'), pattern(2, Tense='Imp')]) is None
    assert joined_feats(feats) == 'Mood=Sub|Person=3|Tense=Imp'
