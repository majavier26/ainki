from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser, Session
from app.chat import (
    NEW_CHAT_TITLE,
    already_answered,
    recent_history,
    save_learner_message,
)
from app.corrections import start_correction
from app.db import SessionFactory, get_session_factory
from app.gloss import job as gloss_job
from app.llm import LLMDep, OptionalLLMDep
from app.me import CurrentUserLanguage
from app.models import Conversation, Language, Message, User, UserLanguage
from app.models.enums import GlossStatus
from app.prompts.chat import chat_system_prompt
from app.replies import is_replying, read_events, start_reply
from app.schemas.conversations import (
    ConversationSummary,
    LastMessage,
    SendMessage,
    Thread,
)
from app.settings import Settings, get_settings
from app.thread import thread_messages

router = APIRouter(prefix='/conversations', tags=['conversations'])

A_REPLY_IS_BEING_WRITTEN = 'A reply is already being written'
GLOSS_STUCK_AFTER = timedelta(seconds=60)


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
async def get_thread(
    conversation_id: UUID,
    user: CurrentUser,
    session: Session,
    llm: OptionalLLMDep,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Thread:
    conversation = await owned_conversation(session, user, conversation_id)
    messages = list(
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at, Message.id)
        )
    )
    # A reply still pending a minute after it was saved lost its job (a restart, or a server
    # that slept): gloss it again. Without a key there's nothing to run it with.
    stuck_before = datetime.now(UTC) - GLOSS_STUCK_AFTER
    for message in messages:
        if (
            llm is not None
            and message.gloss_status == GlossStatus.pending
            and message.created_at < stuck_before
        ):
            gloss_job.start_gloss(
                message.id, llm=llm, settings=settings, session_factory=session_factory
            )
    out, senses = await thread_messages(
        session, messages, user.gloss_language, conversation.user_language_id
    )
    return Thread(
        id=conversation.id,
        title=conversation.title,
        replying=is_replying(conversation.id),
        messages=out,
        senses=senses,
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
    llm: LLMDep,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StreamingResponse:
    conversation = await owned_conversation(session, user, conversation_id)
    user_language = await session.get(UserLanguage, conversation.user_language_id)
    assert user_language is not None  # owned_conversation joined it
    language = await session.get(Language, user_language.language_code)
    assert language is not None

    if is_replying(conversation.id):
        raise HTTPException(status.HTTP_409_CONFLICT, A_REPLY_IS_BEING_WRITTEN)

    # Your message is saved before Claude is called, and only once (LOCAL-0605)
    saved = await save_learner_message(session, conversation, body.id, body.body)
    if saved.inserted:
        # Checked beside the reply, in its own job: nothing waits for it, and a Retry of the
        # same id doesn't check it again (S1-04)
        start_correction(body.id, llm=llm, settings=settings, session_factory=session_factory)
    headers = {'Cache-Control': 'no-cache'}
    if saved.answered_by is not None:
        return StreamingResponse(
            already_answered(saved.answered_by), media_type='text/event-stream', headers=headers
        )

    history = await recent_history(session, conversation.id)
    # Checked again with no await before start_reply: another send may have started one
    # while this request was saving
    if is_replying(conversation.id):
        raise HTTPException(status.HTTP_409_CONFLICT, A_REPLY_IS_BEING_WRITTEN)
    queue, _task = start_reply(
        llm=llm,
        session_factory=session_factory,
        conversation_id=conversation.id,
        system=chat_system_prompt(language.name, user_language.level),
        history=history,
        model=settings.chat_model,
        on_saved=lambda message_id: gloss_job.start_gloss(
            message_id, llm=llm, settings=settings, session_factory=session_factory
        ),
    )
    return StreamingResponse(read_events(queue), media_type='text/event-stream', headers=headers)
