"""The gloss job (LOCAL-0705): runs after a partner message is saved, in its own session.

tag → group → look up → ask the model → check → save. A failure (the model's error, a tagging
error, a broken rule or a contract error) rolls the attempt back and asks once more, with the
error in the request; after a second failure the message stays unglossed and readable. Nothing
ever escapes the task: an unexpected exception is logged with its traceback."""

import logging
import uuid
from dataclasses import dataclass

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionFactory
from app.gloss.checks import GlossRuleError, check_answer
from app.gloss.dictionary import look_up
from app.gloss.grouping import group_words, is_word
from app.gloss.save import save_gloss, set_gloss_status
from app.gloss.tagging import TagError, TaggedSentence, tagger_for
from app.jobs import spawn
from app.llm import LLM, LLMError
from app.models import Conversation, Language, Message, User, UserLanguage
from app.models.enums import GlossStatus, MessageRole
from app.prompts.gloss import (
    GLOSS_PROMPT_VERSION,
    GlossAnswer,
    SentenceToGloss,
    build_gloss_request,
)
from app.settings import Settings

logger = logging.getLogger(__name__)

MAX_GLOSS_TOKENS = 8000
RETRY_LINE = 'Your last answer was rejected: {error}. Answer again, following every rule.'
FAILURES = (LLMError, TagError, GlossRuleError, ValidationError)

# Messages being glossed right now, so a thread read doesn't start a second job for one
_glossing: set[uuid.UUID] = set()


def is_glossing(message_id: uuid.UUID) -> bool:
    return message_id in _glossing


def start_gloss(
    message_id: uuid.UUID, *, llm: LLM, settings: Settings, session_factory: SessionFactory
) -> bool:
    """Starts the gloss job unless one is already running for this message. True if started."""
    if message_id in _glossing:
        return False
    _glossing.add(message_id)

    async def run() -> None:
        try:
            await gloss_message(
                message_id, llm=llm, settings=settings, session_factory=session_factory
            )
        finally:
            _glossing.discard(message_id)

    spawn(run())
    return True


@dataclass(frozen=True)
class Reply:
    """What the job needs to know about the message it glosses."""

    body: str
    user_language_id: uuid.UUID
    language_code: str
    language_name: str
    level: str
    gloss_language: str
    gloss_language_name: str
    context: str | None  # the learner message right before the reply


async def gloss_message(
    message_id: uuid.UUID, *, llm: LLM, settings: Settings, session_factory: SessionFactory
) -> None:
    try:
        async with session_factory() as session:
            await _gloss(session, message_id, llm=llm, settings=settings)
    except Exception:
        logger.exception('Gloss job for message %s failed unexpectedly', message_id)
        try:
            async with session_factory() as session:
                await set_gloss_status(session, message_id, GlossStatus.failed)
                await session.commit()
        except Exception:
            logger.exception('Could not mark message %s failed', message_id)


async def _gloss(
    session: AsyncSession, message_id: uuid.UUID, *, llm: LLM, settings: Settings
) -> None:
    reply = await _load(session, message_id)
    if reply is None:
        logger.warning('Gloss job: message %s is not a partner message', message_id)
        return
    tagger = tagger_for(reply.language_code, reply.language_name, llm, settings.gloss_model)
    tagged: list[TaggedSentence] | None = None
    errors: list[str] = []
    for _attempt in range(2):
        try:
            if tagged is None:
                tagged = await tagger.tag(reply.body)
            if not any(is_word(t) for s in tagged for t in s.tokens):
                # Nothing to gloss, such as a reply of only emoji
                await set_gloss_status(session, message_id, GlossStatus.done)
                await session.commit()
                return
            sentences = [SentenceToGloss(s, group_words(s)) for s in tagged]
            # Looked up again on a retry: the rollback undid anything the last attempt created
            lookup = await look_up(
                session,
                language_code=reply.language_code,
                gloss_language=reply.gloss_language,
                sentences=sentences,
            )
            request = build_gloss_request(
                language_name=reply.language_name,
                level=reply.level,
                gloss_language=reply.gloss_language_name,
                sentences=sentences,
                known=lookup.known,
                context=reply.context,
            )
            content = request.content
            if errors:
                content += '\n\n' + RETRY_LINE.format(error=errors[-1])
            answer = await llm.parse(
                model=settings.gloss_model,
                system=request.system,
                messages=[{'role': 'user', 'content': content}],
                output_format=GlossAnswer,
                max_tokens=MAX_GLOSS_TOKENS,
                effort='medium',
            )
            check_answer(request, answer)
            await save_gloss(
                session,
                message_id=message_id,
                user_language_id=reply.user_language_id,
                language_code=reply.language_code,
                gloss_language=reply.gloss_language,
                found_by=tagger.found_by,
                model=settings.gloss_model,
                prompt_version=GLOSS_PROMPT_VERSION,
                request=request,
                answer=answer,
                lookup=lookup,
            )
            await session.commit()
            return
        except FAILURES as error:
            await session.rollback()
            errors.append(f'{type(error).__name__}: {error}')
            if isinstance(error, TagError):
                tagged = None  # tag again before asking again
    logger.warning(
        'Gloss job for message %s failed twice: %s',
        message_id,
        ' | '.join(errors),
        extra={'event': 'gloss_failed', 'message_id': str(message_id), 'errors': errors},
    )
    await set_gloss_status(session, message_id, GlossStatus.failed)
    await session.commit()


async def _load(session: AsyncSession, message_id: uuid.UUID) -> Reply | None:
    row = (
        await session.execute(
            select(Message, Conversation, UserLanguage, User, Language)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .join(UserLanguage, UserLanguage.id == Conversation.user_language_id)
            .join(User, User.id == UserLanguage.user_id)
            .join(Language, Language.code == UserLanguage.language_code)
            .where(Message.id == message_id)
        )
    ).first()
    if row is None:
        return None
    message, conversation, user_language, user, language = row
    if message.role != MessageRole.partner:
        return None
    gloss_language_name = await session.scalar(
        select(Language.name).where(Language.code == user.gloss_language)
    )
    context = await session.scalar(
        select(Message.body)
        .where(
            Message.conversation_id == conversation.id,
            Message.role == MessageRole.learner,
            Message.created_at < message.created_at,
        )
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    return Reply(
        body=message.body,
        user_language_id=user_language.id,
        language_code=language.code,
        language_name=language.name,
        level=str(user_language.level),
        gloss_language=user.gloss_language,
        gloss_language_name=gloss_language_name or user.gloss_language,
        context=context,
    )
