"""Explain my mistake (S1-04, LOCAL-0901): the first time I open it sets explained_at."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select, update

from app.auth import CurrentUser, Session
from app.models import Conversation, Correction, Message, UserLanguage

router = APIRouter(prefix='/messages', tags=['corrections'])


@router.post('/{message_id}/correction/explained', status_code=status.HTTP_204_NO_CONTENT)
async def mark_explained(message_id: UUID, user: CurrentUser, session: Session) -> Response:
    # Someone else's message, or one with no correction, answers 404
    owned = await session.scalar(
        select(Correction.message_id)
        .join(Message, Message.id == Correction.message_id)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .join(UserLanguage, UserLanguage.id == Conversation.user_language_id)
        .where(Correction.message_id == message_id, UserLanguage.user_id == user.id)
    )
    if owned is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Correction not found')
    # Only the first time is kept
    await session.execute(
        update(Correction)
        .where(Correction.message_id == message_id, Correction.explained_at.is_(None))
        .values(explained_at=func.now())
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
