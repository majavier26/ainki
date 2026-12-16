from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser, Session
from app.models import Language, User, UserLanguage
from app.schemas.me import CurrentLanguage, Me


async def load_me(session: AsyncSession, user: User) -> Me:
    row = (
        await session.execute(
            select(UserLanguage, Language.name)
            .join(Language, Language.code == UserLanguage.language_code)
            .where(UserLanguage.user_id == user.id, UserLanguage.is_current)
        )
    ).one_or_none()

    current = None
    if row is not None:
        user_language, language_name = row
        current = CurrentLanguage(
            id=user_language.id,
            language_code=user_language.language_code,
            language_name=language_name,
            level=user_language.level,
            gloss_view=user_language.gloss_view,
            target_retention=float(user_language.target_retention),
        )
    return Me(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        timezone=user.timezone,
        gloss_language=user.gloss_language,
        current_language=current,
    )


async def current_user_language(user: CurrentUser, session: Session) -> UserLanguage:
    """The language the user studies now. 409 when they haven't picked one yet."""
    user_language = await session.scalar(
        select(UserLanguage).where(UserLanguage.user_id == user.id, UserLanguage.is_current)
    )
    if user_language is None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'Pick a language first')
    return user_language


CurrentUserLanguage = Annotated[UserLanguage, Depends(current_user_language)]
