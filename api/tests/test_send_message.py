import json
import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat import title_from
from app.llm import get_llm
from app.models import Conversation, Message
from app.models.enums import MessageRole
from app.settings import Settings, get_settings
from tests.factories import make_message
from tests.fakes import FakeLLM
from tests.test_conversations import new_chat, signed_in_with


def parse_events(text: str) -> list[tuple[str, Any]]:
    events: list[tuple[str, Any]] = []
    for block in text.strip().split('\n\n'):
        fields = dict(line.split(': ', 1) for line in block.splitlines())
        events.append((fields['event'], json.loads(fields['data'])))
    return events


async def send(client: AsyncClient, chat_id: str, body: str, message_id: str | None = None) -> Any:
    return await client.post(
        f'/api/conversations/{chat_id}/messages',
        json={'id': message_id or str(uuid.uuid4()), 'body': body},
    )


async def messages_of(session: AsyncSession, chat_id: str) -> list[Message]:
    rows = await session.scalars(
        select(Message).where(Message.conversation_id == chat_id).order_by(Message.created_at)
    )
    return list(rows)


async def test_send_streams_the_reply_then_saves_it(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué', ' bon', 'ito!', ' ¿Cuándo los vas a ver?')

    res = await send(client, chat['id'], 'Mis padres vienen de visita en enero.')

    assert res.status_code == 200
    assert res.headers['content-type'].startswith('text/event-stream')
    events = parse_events(res.text)
    deltas = [data for name, data in events if name == 'delta']
    assert ''.join(deltas) == '¡Qué bonito! ¿Cuándo los vas a ver?'
    assert events[-1][0] == 'done'

    learner, partner = await messages_of(session, chat['id'])
    assert learner.role == MessageRole.learner
    assert learner.body == 'Mis padres vienen de visita en enero.'
    assert partner.role == MessageRole.partner
    assert str(partner.id) == events[-1][1]['id']
    assert partner.body == '¡Qué bonito! ¿Cuándo los vas a ver?'
    assert partner.model == 'claude-haiku-5-5'
    assert partner.prompt_version == 'chat-v1'

    conversation = await session.get(Conversation, chat['id'])
    assert conversation is not None
    await session.refresh(conversation)
    assert conversation.updated_at > conversation.created_at


async def test_the_prompt_carries_the_level_and_language(client: AsyncClient, llm: FakeLLM) -> None:
    await signed_in_with(client, 'es')  # added at A2 by the helper
    chat = await new_chat(client)
    llm.reply('¡Hola!')

    await send(client, chat['id'], 'Hola')

    call = llm.calls[-1]
    assert 'Spanish' in call['system']
    assert 'CEFR level A2' in call['system']
    assert call['messages'] == [{'role': 'user', 'content': 'Hola'}]
    assert call['effort'] == 'low'


async def test_two_learner_messages_in_a_row_are_one_turn(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    conversation = await session.get(Conversation, chat['id'])
    assert conversation is not None
    await make_message(session, conversation, body='Hola')  # its reply failed
    llm.reply('¡Hola!')

    await send(client, chat['id'], '¿Estás ahí?')

    assert llm.calls[-1]['messages'] == [{'role': 'user', 'content': 'Hola\n\n¿Estás ahí?'}]


async def test_failure_before_the_first_piece_saves_no_reply(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Hola!', fail_after=0)

    res = await send(client, chat['id'], 'Hola')

    assert parse_events(res.text) == [('error', {'detail': "Claude couldn't reply. Try again."})]
    (learner,) = await messages_of(session, chat['id'])
    assert learner.role == MessageRole.learner


async def test_failure_midway_saves_no_half_reply(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué', ' bon', 'ito!', fail_after=2)

    res = await send(client, chat['id'], 'Hola')

    names = [name for name, _ in parse_events(res.text)]
    assert names == ['delta', 'delta', 'error']
    assert [m.role for m in await messages_of(session, chat['id'])] == [MessageRole.learner]


async def test_first_message_sets_the_title_and_later_ones_do_not(
    client: AsyncClient, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Qué bien!')
    llm.reply('¡Claro!')

    await send(client, chat['id'], 'Mañana voy a la playa con mis amigos de la universidad')
    await send(client, chat['id'], 'Y después vamos a cenar')

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()
    assert thread['title'] == 'Mañana voy a la playa con mis amigos de…'


async def test_reading_the_thread_never_calls_claude(client: AsyncClient, llm: FakeLLM) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Hola!')
    await send(client, chat['id'], 'Hola')
    calls = len(llm.calls)

    thread = (await client.get(f'/api/conversations/{chat["id"]}')).json()

    assert [m['role'] for m in thread['messages']] == ['learner', 'partner']
    assert len(llm.calls) == calls


async def test_body_is_trimmed_and_stored_in_nfc(
    client: AsyncClient, session: AsyncSession, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    llm.reply('¡Sí!')

    await send(client, chat['id'], '  ande\u0301n  ')  # NFD é

    (learner, _) = await messages_of(session, chat['id'])
    assert learner.body == 'andén'


async def test_an_empty_body_is_refused(client: AsyncClient) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)

    res = await send(client, chat['id'], '   ')

    assert res.status_code == 422


async def test_someone_elses_chat_is_refused_before_streaming(client: AsyncClient) -> None:
    await signed_in_with(client, 'es')

    res = await send(client, str(uuid.uuid4()), 'Hola')

    assert res.status_code == 404


async def test_without_an_api_key_chat_answers_503(client: AsyncClient) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    app = client._transport.app  # type: ignore[attr-defined]
    del app.dependency_overrides[get_llm]

    res = await send(client, chat['id'], 'Hola')

    assert res.status_code == 503


def test_title_is_cut_at_a_word_boundary() -> None:
    assert title_from('Hola') == 'Hola'
    assert title_from('  Hola   qué  tal  ') == 'Hola qué tal'
    assert title_from('a' * 50) == 'a' * 40 + '…'
    assert title_from('Mañana voy a la playa con mis amigos de la uni') == (
        'Mañana voy a la playa con mis amigos de…'
    )


def _use_openai(client: AsyncClient, settings: Settings, **update: Any) -> None:
    app = client._transport.app  # type: ignore[attr-defined]
    openai_settings = settings.model_copy(
        update={'ai_provider': 'openai', 'chat_model': 'gpt-test-mini', **update}
    )
    app.dependency_overrides[get_settings] = lambda: openai_settings


async def test_openai_without_its_key_answers_503_naming_it(
    client: AsyncClient, settings: Settings
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    _use_openai(client, settings)
    app = client._transport.app  # type: ignore[attr-defined]
    del app.dependency_overrides[get_llm]

    res = await send(client, chat['id'], 'Hola')

    assert res.status_code == 503
    assert res.json()['detail'] == 'Chat is off: OPENAI_API_KEY is not set'


async def test_openai_reply_records_its_model_and_names_the_provider_on_failure(
    client: AsyncClient, session: AsyncSession, settings: Settings, llm: FakeLLM
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    _use_openai(client, settings)
    llm.name = 'The AI'
    llm.reply('¡Hola!')
    llm.reply('¡Hola!', fail_after=0)

    await send(client, chat['id'], 'Hola')
    failed = await send(client, chat['id'], '¿Qué tal?')

    _, partner, _ = await messages_of(session, chat['id'])
    assert partner.model == 'gpt-test-mini'
    assert llm.calls[0]['model'] == 'gpt-test-mini'
    assert parse_events(failed.text) == [('error', {'detail': "The AI couldn't reply. Try again."})]
