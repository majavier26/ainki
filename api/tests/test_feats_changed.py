"""LOCAL-0908: feats_changed comes from spaCy, comparing the word I wrote with the one that
replaced it. Pinned to es_core_news_md's answers."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.corrections import compare_feats
from app.db import SessionFactory
from app.gloss.taggers import spacy_es
from app.gloss.tagging import Token, local_tagger_for
from app.prompts.correction import Change, CorrectionAnswer, NewRule
from app.settings import Settings
from tests.fakes import FakeLLM
from tests.test_corrections import items_of, learner_message, recorded, run


def token(text: str, lemma: str, **feats: str) -> Token:
    return Token(0, text, 0, len(text), lemma, 'VERB', feats, None, None)


def test_compare_feats_gives_old_then_new_for_changed_added_and_removed() -> None:
    old = token('decía', 'decir', Mood='Ind', Tense='Imp', Person='3')
    new = token('dijera', 'decir', Mood='Sub', Tense='Imp', VerbForm='Fin')
    assert compare_feats(old, new) == {
        'Mood': ['Ind', 'Sub'],
        'Person': ['3', None],
        'VerbForm': [None, 'Fin'],
    }


def test_compare_feats_is_none_for_another_lemma_or_no_change() -> None:
    assert compare_feats(token('dije', 'decir', Mood='Ind'), token('hice', 'hacer')) is None
    assert (
        compare_feats(token('dijo', 'decir', Mood='Ind'), token('Dijo', 'decir', Mood='Ind'))
        is None
    )


async def test_decia_to_dijera_changes_the_mood(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'Si yo decía la verdad, ella se enojaría.')
    llm.answer(await recorded(session, 'si_decia'))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    assert (item.original, item.replacement) == ('decía', 'dijera')
    # Everything else es_core_news_md reports (Number, Person, Tense, VerbForm) is the same
    assert item.feats_changed == {'Mood': ['Ind', 'Sub']}


async def test_la_to_el_changes_the_gender(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session, 'La problema es grande.')
    llm.answer(await recorded(session, 'la_problema'))

    await run(message, llm, settings, session_factory)

    (item,) = await items_of(session, message)
    assert item.feats_changed == {'Gender': ['Fem', 'Masc']}


async def test_two_words_to_one_gives_null(
    session: AsyncSession, llm: FakeLLM, settings: Settings, session_factory: SessionFactory
) -> None:
    message = await learner_message(session)
    llm.answer(await recorded(session, 'yo_quiero'))

    await run(message, llm, settings, session_factory)

    yo, que_visito = await items_of(session, message)
    assert que_visito.original == 'que visito'
    assert que_visito.feats_changed is None
    assert yo.feats_changed is None  # unnecessary: nothing to compare


async def test_a_language_without_a_tagger_gives_null_and_never_loads_spacy(
    session: AsyncSession,
    llm: FakeLLM,
    settings: Settings,
    session_factory: SessionFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_spacy() -> None:
        raise AssertionError('spaCy was loaded')

    monkeypatch.setattr(spacy_es, 'spanish_tagger', no_spacy)
    message = await learner_message(session, 'I goes home.', language='en')
    llm.answer(
        CorrectionAnswer(
            natural=False,
            changes=[
                Change(
                    operation='replaced',
                    first=2,
                    last=2,
                    replacement='go',
                    type='agreement',
                    new_rule=NewRule(topic_name='Verb agreement', name='I takes go'),
                    note='With "I", the verb is "go".',
                )
            ],
        )
    )

    await run(message, llm, settings, session_factory)

    assert local_tagger_for('en') is None
    (item,) = await items_of(session, message)
    assert item.replacement == 'go'
    assert item.feats_changed is None
