from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser, Session
from app.chat import NEW_CHAT_TITLE, recent_history, reply_events, title_from
from app.claude import ClaudeDep
from app.db import SessionFactory, get_session_factory
from app.me import CurrentUserLanguage
from app.models import Conversation, Language, Message, User, UserLanguage
from app.models.enums import MessageRole
from app.prompts.chat import chat_system_prompt
from app.schemas.conversations import (
    ConversationSummary,
    LastMessage,
    MessageOut,
    SendMessage,
    Thread,
)
from app.settings import Settings, get_settings

router = APIRouter(prefix='/conversations', tags=['conversations'])


async def owned_conversation(
    session: AsyncSession, user: User, conversation_id: UUID
) -> Conversation:
    # Someone else's chat answers 404, not 403, so ids can't be probed
    conversation = await session.scalar(
        select(Conversation)
        .join(UserLanguage, UserLanguage.id == Conversation.user_language_id)
        .where(Conversation.id == conversation_id, UserLanguage.user_id == user.id)
    )
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Chat not found')
    return conversation


@router.get('', response_model=list[ConversationSummary], response_model_exclude_none=True)
async def list_conversations(
    user_language: CurrentUserLanguage, session: Session
) -> list[ConversationSummary]:
    # Each chat's last message in the same query: a lateral join, not one query per chat
    last = (
        select(Message.role, Message.body, Message.created_at)
        .where(Message.conversation_id == Conversation.id)
        .order_by(Message.created_at.desc())
        .limit(1)
        .lateral('last_message')
    )
    rows = await session.execute(
        select(Conversation, last.c.role, last.c.body, last.c.created_at)
        .outerjoin(last, true())
        .where(Conversation.user_language_id == user_language.id)
        .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
    )
    return [
        ConversationSummary(
            id=conversation.id,
            title=conversation.title,
            updated_at=conversation.updated_at,
            last_message=None
            if role is None
            else LastMessage(role=role, body=body, created_at=created_at),
        )
        for conversation, role, body, created_at in rows
    ]


@router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=ConversationSummary,
    response_model_exclude_none=True,
)
async def create_conversation(
    user_language: CurrentUserLanguage, session: Session
) -> ConversationSummary:
    conversation = Conversation(user_language_id=user_language.id, title=NEW_CHAT_TITLE)
    session.add(conversation)
    await session.flush()
    await session.refresh(conversation)
    out = ConversationSummary(
        id=conversation.id, title=conversation.title, updated_at=conversation.updated_at
    )
    await session.commit()
    return out


@router.get('/{conversation_id}', response_model=Thread, response_model_exclude_none=True)
async def get_thread(conversation_id: UUID, user: CurrentUser, session: Session) -> Thread:
    conversation = await owned_conversation(session, user, conversation_id)
    messages = await session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at, Message.id)
    )
    return Thread(
        id=conversation.id,
        title=conversation.title,
        messages=[
            MessageOut(id=m.id, role=m.role, body=m.body, created_at=m.created_at) for m in messages
        ],
    )


@router.post(
    '/{conversation_id}/messages',
    response_class=StreamingResponse,
    responses={200: {'content': {'text/event-stream': {}}}},
)
async def send_message(
    conversation_id: UUID,
    body: SendMessage,
    user: CurrentUser,
    session: Session,
    claude: ClaudeDep,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StreamingResponse:
    conversation = await owned_conversation(session, user, conversation_id)
    user_language = await session.get(UserLanguage, conversation.user_language_id)
    assert user_language is not None  # owned_conversation joined it
    language = await session.get(Language, user_language.language_code)
    assert language is not None

    # Your message is saved before Claude is called
    session.add(
        Message(
            id=body.id,
            conversation_id=conversation.id,
            role=MessageRole.learner,
            body=body.body,
        )
    )
    if conversation.title == NEW_CHAT_TITLE:
        conversation.title = title_from(body.body)
    conversation.updated_at = func.clock_timestamp()
    await session.commit()

    history = await recent_history(session, conversation.id)
    events = reply_events(
        claude=claude,
        session_factory=session_factory,
        conversation_id=conversation.id,
        system=chat_system_prompt(language.name, user_language.level),
        history=history,
        model=settings.chat_model,
    )
    return StreamingResponse(
        events, media_type='text/event-stream', headers={'Cache-Control': 'no-cache'}
    )
