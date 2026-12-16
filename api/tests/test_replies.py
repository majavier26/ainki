"""LOCAL-0606: the reply is written by a task of its own, so it's saved even when the browser
leaves mid-reply."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation
from app.models.enums import MessageRole
from app.replies import is_replying, read_events, start_reply
from tests.factories import make_conversation, make_message, make_user, make_user_language
from tests.fakes import FakeClaude
from tests.test_conversations import new_chat, signed_in_with
from tests.test_send_message import messages_of, parse_events, send


async def test_a_reader_that_leaves_mid_reply_still_gets_the_reply_saved(
    session: AsyncSession, claude: FakeClaude
) -> None:
    user_language = await make_user_language(session, await make_user(session))
    conversation: Conversation = await make_conversation(session, user_language)
    learner = await make_message(session, conversation, body='Hola')

    @asynccontextmanager
    async def test_session() -> AsyncIterator[AsyncSession]:
        yield session

    claude.reply('¡Ho', 'la!', pause_after=1)
    queue, task = start_reply(
        claude=claude,
        session_factory=test_session,
        conversation_id=conversation.id,
        system='system',
        history=[learner],
        model='claude-haiku-5-5',
    )
    events = read_events(queue)

    first = await anext(events)
    assert first.startswith('event: delta')
    # The browser leaves: Starlette closes the response's generator
    await events.aclose()
    assert is_replying(conversation.id)

    claude.gate.set()
    await task

    roles = [m.role for m in await messages_of(session, str(conversation.id))]
    assert roles == [MessageRole.learner, MessageRole.partner]
    assert not is_replying(conversation.id)


async def test_the_thread_says_replying_while_a_reply_is_written(
    client: AsyncClient, session: AsyncSession, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    claude.reply('¡Ho', 'la!', pause_after=1)

    sending = asyncio.create_task(send(client, chat['id'], 'Hola'))
    await claude.paused.wait()

    during = (await client.get(f'/api/conversations/{chat["id"]}')).json()
    assert during['replying'] is True
    assert [m['role'] for m in during['messages']] == ['learner']

    claude.gate.set()
    res = await sending
    assert parse_events(res.text)[-1][0] == 'done'

    after = (await client.get(f'/api/conversations/{chat["id"]}')).json()
    assert after['replying'] is False
    assert [m['role'] for m in after['messages']] == ['learner', 'partner']


async def test_a_second_send_during_a_reply_is_refused(
    client: AsyncClient, session: AsyncSession, claude: FakeClaude
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    claude.reply('¡Ho', 'la!', pause_after=1)

    sending = asyncio.create_task(send(client, chat['id'], 'Hola'))
    await claude.paused.wait()
    second = await send(client, chat['id'], '¿Estás ahí?')

    assert second.status_code == 409
    assert second.json()['detail'] == 'A reply is already being written'

    claude.gate.set()
    await sending
    assert len(await messages_of(session, chat['id'])) == 2  # the refused one wasn't saved


async def test_a_new_thread_is_not_replying(client: AsyncClient) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    assert thread['replying'] is False
