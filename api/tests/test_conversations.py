import unicodedata
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Message, User, UserLanguage
from app.models.enums import MessageRole
from tests.conftest import OTHER_ALLOWED_EMAIL
from tests.factories import make_conversation, make_message, make_user, make_user_language
from tests.test_auth import sign_up
from tests.test_user_languages import add


async def signed_in_with(client: AsyncClient, *codes: str) -> list[Any]:
    """Signs up and adds each language in order; the last one is current."""
    await sign_up(client)
    return [(await add(client, code)).json() for code in codes]


async def new_chat(client: AsyncClient) -> Any:
    res = await client.post('/api/conversations', json={})
    assert res.status_code == 201
    return res.json()


async def user_language(session: AsyncSession, row: Any) -> UserLanguage:
    found = await session.get(UserLanguage, row['id'])
    assert found is not None
    return found


# --- the API


async def test_new_chat_is_titled_new_chat_and_has_no_last_message(client: AsyncClient) -> None:
    await signed_in_with(client, 'es')

    chat = await new_chat(client)

    assert chat['title'] == 'New chat'
    assert 'last_message' not in chat  # left out, not null
    listed = (await client.get('/api/conversations')).json()
    assert [row['id'] for row in listed] == [chat['id']]
    assert 'last_message' not in listed[0]


async def test_new_chat_needs_a_current_language(client: AsyncClient) -> None:
    await sign_up(client)

    res = await client.post('/api/conversations', json={})

    assert res.status_code == 409


async def test_list_is_newest_first_with_each_last_message(
    client: AsyncClient, session: AsyncSession
) -> None:
    (spanish,) = await signed_in_with(client, 'es')
    older = await new_chat(client)
    newer = await new_chat(client)
    conversation = await session.get(Conversation, older['id'])
    assert conversation is not None
    await make_message(session, conversation, body='Hola')
    await make_message(session, conversation, role=MessageRole.partner, body='¡Hola! ¿Qué tal?')
    # The older chat got a message, so it moves to the top
    await session.execute(
        update(Conversation)
        .where(Conversation.id == older['id'])
        .values(updated_at=datetime.now(UTC) + timedelta(minutes=1))
    )

    listed = (await client.get('/api/conversations')).json()

    assert [row['id'] for row in listed] == [older['id'], newer['id']]
    assert listed[0]['last_message']['role'] == 'partner'
    assert listed[0]['last_message']['body'] == '¡Hola! ¿Qué tal?'
    assert spanish['language_code'] == 'es'


async def test_list_holds_only_the_current_language(client: AsyncClient) -> None:
    spanish, _turkish = await signed_in_with(client, 'es', 'tr')
    turkish_chat = await new_chat(client)
    await client.post(
        f'/api/user-languages/{spanish["id"]}/make-current',
        headers={'content-type': 'application/json'},
    )
    spanish_chat = await new_chat(client)

    listed = (await client.get('/api/conversations')).json()

    assert [row['id'] for row in listed] == [spanish_chat['id']]
    assert turkish_chat['id'] not in {row['id'] for row in listed}


async def test_thread_returns_messages_oldest_first(
    client: AsyncClient, session: AsyncSession
) -> None:
    await signed_in_with(client, 'es')
    chat = await new_chat(client)
    conversation = await session.get(Conversation, chat['id'])
    assert conversation is not None
    first = await make_message(session, conversation, body='Mis padres vienen de visita.')
    second = await make_message(
        session, conversation, role=MessageRole.partner, body='¡Qué bonito!'
    )

    res = await client.get(f'/api/conversations/{chat["id"]}')

    assert res.status_code == 200
    thread = res.json()
    assert thread['title'] == 'New chat'
    assert [m['id'] for m in thread['messages']] == [str(first.id), str(second.id)]
    assert set(thread['messages'][0]) == {'id', 'role', 'body', 'created_at'}


async def test_someone_elses_chat_answers_404(client: AsyncClient, session: AsyncSession) -> None:
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    their_language = await make_user_language(session, stranger)
    their_chat = await make_conversation(session, their_language)
    await signed_in_with(client, 'es')

    res = await client.get(f'/api/conversations/{their_chat.id}')

    assert res.status_code == 404


async def test_thread_needs_sign_in(client: AsyncClient) -> None:
    res = await client.get('/api/conversations/00000000-0000-0000-0000-000000000000')

    assert res.status_code == 401


# --- the tables


@pytest.fixture
async def conversation(session: AsyncSession) -> Conversation:
    user: User = await make_user(session)
    return await make_conversation(session, await make_user_language(session, user))


async def test_partner_message_without_model_is_rejected(
    session: AsyncSession, conversation: Conversation
) -> None:
    with pytest.raises(IntegrityError, match='ck_messages_partner_has_model'):
        await make_message(
            session, conversation, role=MessageRole.partner, model=None, prompt_version=None
        )


async def test_learner_message_with_model_is_rejected(
    session: AsyncSession, conversation: Conversation
) -> None:
    with pytest.raises(IntegrityError, match='ck_messages_partner_has_model'):
        await make_message(session, conversation, model='claude-test', prompt_version='chat-test')


async def test_model_without_prompt_version_is_rejected(
    session: AsyncSession, conversation: Conversation
) -> None:
    with pytest.raises(IntegrityError, match='ck_messages_model_has_prompt'):
        await make_message(session, conversation, role=MessageRole.partner, prompt_version=None)


async def test_body_in_nfd_is_rejected(session: AsyncSession, conversation: Conversation) -> None:
    with pytest.raises(IntegrityError, match='ck_messages_body_is_nfc'):
        await make_message(session, conversation, body=unicodedata.normalize('NFD', 'andén'))


async def test_empty_body_is_rejected(session: AsyncSession, conversation: Conversation) -> None:
    with pytest.raises(IntegrityError, match='ck_messages_body_length'):
        await make_message(session, conversation, body='')


async def test_messages_saved_in_one_transaction_keep_their_order(
    session: AsyncSession, conversation: Conversation
) -> None:
    first = await make_message(session, conversation, body='uno')
    second = await make_message(session, conversation, body='dos')

    assert first.created_at < second.created_at  # clock_timestamp(), not now()


async def test_deleting_a_conversation_deletes_its_messages(
    session: AsyncSession, conversation: Conversation
) -> None:
    await make_message(session, conversation)
    await make_message(session, conversation, role=MessageRole.partner, body='¡Qué bien!')

    await session.execute(delete(Conversation).where(Conversation.id == conversation.id))

    count = await session.scalar(
        select(func.count()).select_from(Message).where(Message.conversation_id == conversation.id)
    )
    assert count == 0
