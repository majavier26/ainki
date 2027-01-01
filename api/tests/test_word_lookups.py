"""LOCAL-0804: each bubble I open is logged once, with the sentence's language."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Sentence, WordLookup
from tests.conftest import OTHER_ALLOWED_EMAIL
from tests.factories import make_lexeme, make_user, make_user_language
from tests.test_conversations import signed_in_with


async def sentence_in(
    session: AsyncSession, user_language_id: uuid.UUID, por: int, favor: int, ve: int
) -> Sentence:
    """Por favor ve. An idiom (s1, por favor) and a plain word (s2, ve)."""
    segments: list[dict[str, Any]] = [
        {
            'id': 's1',
            'gloss': 'please',
            'lexeme': por,
            'feats': {},
            'words': [
                {'start': 0, 'end': 3, 'gloss': 'for', 'feats': {}},
                {'start': 4, 'end': 9, 'gloss': 'favour', 'lexeme': favor, 'feats': {}},
            ],
        },
        {
            'id': 's2',
            'gloss': 'go',
            'feats': {},
            'words': [{'start': 10, 'end': 12, 'gloss': 'go', 'lexeme': ve, 'feats': {}}],
        },
    ]
    sentence = Sentence(
        language_code='es',
        text='Por favor ve.',
        user_language_id=user_language_id,
        position=0,
        model='m',
        prompt_version='v',
        segments=segments,
    )
    session.add(sentence)
    await session.flush()
    return sentence


async def setup(client: AsyncClient, session: AsyncSession) -> tuple[Sentence, list[int]]:
    (spanish,) = await signed_in_with(client, 'es')
    ids = [
        (await make_lexeme(session, lemma=lemma, upos=upos)).id
        for lemma, upos in (('por favor', 'ADV'), ('favor', 'NOUN'), ('ir', 'VERB'))
    ]
    return await sentence_in(session, uuid.UUID(spanish['id']), *ids), ids


async def lookups(session: AsyncSession) -> list[WordLookup]:
    return list((await session.scalars(select(WordLookup))).all())


async def test_a_lookup_is_saved_with_the_sentences_language(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, (_, _, ve) = await setup(client, session)

    res = await client.post(
        '/api/word-lookups', json={'sentence_id': sentence.id, 'segment': 's2', 'lexeme_id': ve}
    )

    assert res.status_code == 204
    (saved,) = await lookups(session)
    assert (saved.user_language_id, saved.sentence_id, saved.segment, saved.lexeme_id) == (
        sentence.user_language_id,
        sentence.id,
        's2',
        ve,
    )
    assert saved.looked_up_at is not None


async def test_an_idiom_accepts_its_own_lexeme_and_its_words(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, (por_favor, favor, _) = await setup(client, session)

    for lexeme_id in (por_favor, favor):
        res = await client.post(
            '/api/word-lookups',
            json={'sentence_id': sentence.id, 'segment': 's1', 'lexeme_id': lexeme_id},
        )
        assert res.status_code == 204
    assert len(await lookups(session)) == 2


async def test_someone_elses_sentence_answers_404(
    client: AsyncClient, session: AsyncSession
) -> None:
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    their_language = await make_user_language(session, stranger)
    _, (por_favor, favor, ve) = await setup(client, session)
    theirs = await sentence_in(session, their_language.id, por_favor, favor, ve)

    res = await client.post(
        '/api/word-lookups', json={'sentence_id': theirs.id, 'segment': 's2', 'lexeme_id': ve}
    )

    assert res.status_code == 404
    assert await lookups(session) == []


async def test_a_missing_sentence_answers_404(client: AsyncClient, session: AsyncSession) -> None:
    await setup(client, session)

    res = await client.post(
        '/api/word-lookups', json={'sentence_id': 999_999_999, 'segment': 's1', 'lexeme_id': 1}
    )

    assert res.status_code == 404


async def test_a_wrong_segment_or_lexeme_answers_422(
    client: AsyncClient, session: AsyncSession
) -> None:
    sentence, (por_favor, _, ve) = await setup(client, session)

    for body in (
        {'sentence_id': sentence.id, 'segment': 's9', 'lexeme_id': ve},
        {'sentence_id': sentence.id, 'segment': 's2', 'lexeme_id': por_favor},
        {'sentence_id': sentence.id, 'segment': 'two', 'lexeme_id': ve},
        {'sentence_id': sentence.id, 'segment': 's2', 'lexeme_id': ve, 'user_language_id': 'x'},
    ):
        res = await client.post('/api/word-lookups', json=body)
        assert res.status_code == 422, body
    assert await lookups(session) == []


async def test_a_lookup_needs_sign_in(client: AsyncClient) -> None:
    res = await client.post(
        '/api/word-lookups', json={'sentence_id': 1, 'segment': 's1', 'lexeme_id': 1}
    )

    assert res.status_code == 401
