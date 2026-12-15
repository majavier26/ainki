from typing import Any

import pytest
from httpx import AsyncClient

from tests.conftest import ALLOWED_EMAIL, OTHER_ALLOWED_EMAIL

PASSWORD = 'correct horse battery'


def sign_up_body(**overrides: Any) -> dict[str, Any]:
    return {
        'email': ALLOWED_EMAIL,
        'password': PASSWORD,
        'display_name': 'Ian',
        'timezone': 'Asia/Manila',
        **overrides,
    }


async def sign_up(client: AsyncClient, **overrides: Any) -> Any:
    return await client.post('/api/auth/sign-up', json=sign_up_body(**overrides))


async def test_sign_up_from_an_allowed_email_succeeds(client: AsyncClient) -> None:
    res = await sign_up(client, email='  IAN@Example.com ')

    assert res.status_code == 201
    body = res.json()
    assert body['email'] == ALLOWED_EMAIL
    assert body['timezone'] == 'Asia/Manila'
    assert body['gloss_language'] == 'en'
    assert 'current_language' not in body  # left out, not null
    assert 'password_hash' not in body


async def test_allowlist_ignores_case_and_spaces(client: AsyncClient) -> None:
    res = await sign_up(client, email=OTHER_ALLOWED_EMAIL)
    assert res.status_code == 201


async def test_sign_up_from_any_other_email_is_refused(client: AsyncClient) -> None:
    res = await sign_up(client, email='stranger@example.com')

    assert res.status_code == 403
    assert (await client.get('/api/me')).status_code == 401


async def test_duplicate_email_gets_409(client: AsyncClient) -> None:
    await sign_up(client)
    res = await sign_up(client, email=ALLOWED_EMAIL.upper())

    assert res.status_code == 409


@pytest.mark.parametrize(
    'overrides',
    [{'password': 'elevenchars'}, {'timezone': 'Mars/Olympus_Mons'}, {'timezone': ''}],
    ids=['short password', 'unknown time zone', 'empty time zone'],
)
async def test_invalid_sign_up_gets_422(client: AsyncClient, overrides: dict[str, Any]) -> None:
    res = await sign_up(client, **overrides)
    assert res.status_code == 422


async def test_wrong_password_and_unknown_email_get_the_same_401(client: AsyncClient) -> None:
    await sign_up(client)
    await client.post('/api/auth/sign-out', headers={'content-type': 'application/json'})

    wrong_password = await client.post(
        '/api/auth/sign-in', json={'email': ALLOWED_EMAIL, 'password': 'not the password'}
    )
    unknown_email = await client.post(
        '/api/auth/sign-in', json={'email': 'nobody@example.com', 'password': PASSWORD}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_me_follows_sign_in_and_sign_out(client: AsyncClient) -> None:
    await sign_up(client)
    signed_out = await client.post(
        '/api/auth/sign-out', headers={'content-type': 'application/json'}
    )
    assert signed_out.status_code == 204
    assert (await client.get('/api/me')).status_code == 401

    res = await client.post(
        '/api/auth/sign-in', json={'email': ALLOWED_EMAIL, 'password': PASSWORD}
    )
    assert res.status_code == 200
    assert (await client.get('/api/me')).status_code == 200

    await client.post('/api/auth/sign-out', headers={'content-type': 'application/json'})
    assert (await client.get('/api/me')).status_code == 401


async def test_patch_me_updates_timezone_and_name(client: AsyncClient) -> None:
    await sign_up(client)

    res = await client.patch('/api/me', json={'timezone': 'Europe/Madrid', 'display_name': 'I'})

    assert res.status_code == 200
    assert (res.json()['timezone'], res.json()['display_name']) == ('Europe/Madrid', 'I')


async def test_a_write_that_is_not_json_gets_415(client: AsyncClient) -> None:
    res = await client.post(
        '/api/auth/sign-in',
        content=f'email={ALLOWED_EMAIL}&password={PASSWORD}',
        headers={'content-type': 'application/x-www-form-urlencoded'},
    )
    assert res.status_code == 415


async def test_an_extra_key_gets_422(client: AsyncClient) -> None:
    res = await sign_up(client, is_admin=True)
    assert res.status_code == 422
