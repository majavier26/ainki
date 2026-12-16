from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserLanguage
from app.models.enums import Cefr
from tests.factories import make_user
from tests.test_auth import sign_up


async def add(client: AsyncClient, code: str, level: str = 'A2') -> Any:
    return await client.post('/api/user-languages', json={'language_code': code, 'level': level})


async def current_codes(client: AsyncClient) -> list[str]:
    rows = (await client.get('/api/user-languages')).json()
    return [row['language_code'] for row in rows if row['is_current']]


async def test_languages_lists_the_seeded_ones(client: AsyncClient) -> None:
    await sign_up(client)
    res = await client.get('/api/languages')

    assert res.status_code == 200
    assert {row['code'] for row in res.json()} == {'es', 'tr', 'ja', 'en'}
    assert set(res.json()[0]) == {'code', 'name', 'latin_script', 'direction'}


async def test_adding_a_language_makes_it_current(client: AsyncClient) -> None:
    await sign_up(client)

    first = await add(client, 'es')
    assert first.status_code == 201
    assert first.json()['is_current'] is True
    me = (await client.get('/api/me')).json()
    assert me['current_language']['language_code'] == 'es'
    assert me['current_language']['language_name'] == 'Spanish'

    await add(client, 'tr', 'A1')
    assert await current_codes(client) == ['tr']
    rows = (await client.get('/api/user-languages')).json()
    assert [row['language_code'] for row in rows] == ['tr', 'es']  # current one first


async def test_make_current_leaves_exactly_one_current(client: AsyncClient) -> None:
    await sign_up(client)
    spanish = (await add(client, 'es')).json()
    await add(client, 'tr')
    await add(client, 'ja')

    res = await client.post(
        f'/api/user-languages/{spanish["id"]}/make-current',
        headers={'content-type': 'application/json'},
    )

    assert res.status_code == 200
    assert res.json()['current_language']['id'] == spanish['id']
    assert await current_codes(client) == ['es']


async def test_another_users_language_answers_404(
    client: AsyncClient, session: AsyncSession
) -> None:
    await sign_up(client)
    stranger = await make_user(session, email='stranger@example.com')
    theirs = UserLanguage(user_id=stranger.id, language_code='es', level=Cefr.B1)
    session.add(theirs)
    await session.flush()

    patch = await client.patch(f'/api/user-languages/{theirs.id}', json={'level': 'C1'})
    make_current = await client.post(
        f'/api/user-languages/{theirs.id}/make-current',
        headers={'content-type': 'application/json'},
    )

    assert (patch.status_code, make_current.status_code) == (404, 404)


async def test_adding_the_same_language_twice_gets_409(client: AsyncClient) -> None:
    await sign_up(client)
    await add(client, 'es')

    assert (await add(client, 'es', 'B1')).status_code == 409


async def test_unknown_language_gets_422(client: AsyncClient) -> None:
    await sign_up(client)
    assert (await add(client, 'xx')).status_code == 422


async def test_patch_updates_level_view_and_retention(client: AsyncClient) -> None:
    await sign_up(client)
    spanish = (await add(client, 'es')).json()

    res = await client.patch(
        f'/api/user-languages/{spanish["id"]}',
        json={'level': 'B1', 'gloss_view': 'word_by_word', 'target_retention': 0.85},
    )

    assert res.status_code == 200
    body = res.json()
    assert (body['level'], body['gloss_view'], body['target_retention']) == (
        'B1',
        'word_by_word',
        0.85,
    )


async def test_target_retention_099_gets_422(client: AsyncClient) -> None:
    await sign_up(client)
    spanish = (await add(client, 'es')).json()

    res = await client.patch(
        f'/api/user-languages/{spanish["id"]}', json={'target_retention': 0.99}
    )

    assert res.status_code == 422


async def test_language_endpoints_need_sign_in(client: AsyncClient) -> None:
    assert (await client.get('/api/languages')).status_code == 401
    assert (await client.get('/api/user-languages')).status_code == 401
