"""LOCAL-0605: the browser makes the message id, so sending it twice saves it once."""

import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation
from app.models.enums import MessageRole
from tests.factories import make_message
from tests.fakes import FakeClaude
from tests.test_conversations import new_chat, signed_in_with
from tests.test_send_message import messages_of, parse_events, send


async def test_the_same_id_twice_saves_one_message_and_one_reply(
    client: AsyncClient, session: AsyncSession, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    message_id = str(uuid.uuid4())
    claude.reply('¡Hola!')

    first = await send(client, chat['id'], 'Hola', message_id)
    second = await send(client, chat['id'], 'Hola', message_id)

    assert len(claude.calls) == 1
    first_done = parse_events(first.text)[-1]
    assert parse_events(second.text) == [first_done]  # the saved reply, not a new one
    assert [m.role for m in await messages_of(session, chat['id'])] == [
        MessageRole.learner,
        MessageRole.partner,
    ]


async def test_retry_after_a_failed_reply_gets_a_reply_without_a_second_message(
    client: AsyncClient, session: AsyncSession, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    message_id = str(uuid.uuid4())
    claude.reply('¡Ho', fail_after=1)
    claude.reply('¡Hola!')

    failed = await send(client, chat['id'], 'Hola', message_id)
    retried = await send(client, chat['id'], 'Hola', message_id)

    assert parse_events(failed.text)[-1][0] == 'error'
    assert parse_events(retried.text)[-1][0] == 'done'
    assert len(claude.calls) == 2
    learner, partner = await messages_of(session, chat['id'])
    assert str(learner.id) == message_id
    assert partner.body == '¡Hola!'


async def test_retry_does_not_change_the_title_again(
    client: AsyncClient, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    message_id = str(uuid.uuid4())
    claude.reply('x', fail_after=0)
    claude.reply('¡Hola!')

    await send(client, chat['id'], 'Hola', message_id)
    await send(client, chat['id'], 'Otro texto', message_id)

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()
    assert thread['title'] == 'Hola'
    assert thread['messages'][0]['body'] == 'Hola'  # the saved body, not the resent one


async def test_an_older_message_followed_by_yours_cannot_be_retried(
    client: AsyncClient, session: AsyncSession
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    conversation = await session.get(Conversation, chat['id'])
    assert conversation is not None
    older = await make_message(session, conversation, body='Hola')
    await make_message(session, conversation, body='¿Estás ahí?')

    res = await send(client, chat['id'], 'Hola', str(older.id))

    assert res.status_code == 409
    assert res.json()['detail'] == 'Only your last message can be retried'


async def test_an_id_from_another_chat_is_refused(
    client: AsyncClient, session: AsyncSession, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    first_chat = await new_chat(client)
    second_chat = await new_chat(client)
    message_id = str(uuid.uuid4())
    claude.reply('¡Hola!')
    await send(client, first_chat['id'], 'Hola', message_id)

    res = await send(client, second_chat['id'], 'Hola', message_id)

    assert res.status_code == 409
    assert res.json()['detail'] == 'That message id is taken'


async def test_a_partner_messages_id_is_refused(client: AsyncClient, session: AsyncSession) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    conversation = await session.get(Conversation, chat['id'])
    assert conversation is not None
    await make_message(session, conversation, body='Hola')
    partner = await make_message(session, conversation, role=MessageRole.partner, body='¡Hola!')

    res = await send(client, chat['id'], 'Hola', str(partner.id))

    assert res.status_code == 409
