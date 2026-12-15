from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser, Session
from app.me import load_me
from app.models import Language, User, UserLanguage
from app.schemas.languages import UserLanguageCreate, UserLanguageOut, UserLanguageUpdate
from app.schemas.me import Me

router = APIRouter(prefix='/user-languages', tags=['user-languages'])


def to_out(user_language: UserLanguage, language_name: str) -> UserLanguageOut:
    return UserLanguageOut(
        id=user_language.id,
        language_code=user_language.language_code,
        language_name=language_name,
        level=user_language.level,
        gloss_view=user_language.gloss_view,
        target_retention=float(user_language.target_retention),
        is_current=user_language.is_current,
    )


async def owned(session: AsyncSession, user: User, user_language_id: UUID) -> UserLanguage:
    # Someone else's row answers 404, not 403, so ids can't be probed
    user_language = await session.scalar(
        select(UserLanguage).where(
            UserLanguage.id == user_language_id, UserLanguage.user_id == user.id
        )
    )
    if user_language is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Language not found')
    return user_language


async def language_name(session: AsyncSession, code: str) -> str:
    name = await session.scalar(select(Language.name).where(Language.code == code))
    if name is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f'Unknown language {code!r}')
    return name


async def clear_current(session: AsyncSession, user: User) -> None:
    # Cleared first, then set, in the caller's transaction. The partial unique index from
    # 0001 is the backstop
    await session.execute(
        update(UserLanguage)
        .where(UserLanguage.user_id == user.id, UserLanguage.is_current)
        .values(is_current=False)
    )


@router.get('', response_model=list[UserLanguageOut], response_model_exclude_none=True)
async def list_user_languages(user: CurrentUser, session: Session) -> list[UserLanguageOut]:
    rows = await session.execute(
        select(UserLanguage, Language.name)
        .join(Language, Language.code == UserLanguage.language_code)
        .where(UserLanguage.user_id == user.id)
        .order_by(UserLanguage.is_current.desc(), UserLanguage.created_at, Language.name)
    )
    return [to_out(user_language, name) for user_language, name in rows]


@router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=UserLanguageOut,
    response_model_exclude_none=True,
)
async def add_user_language(
    body: UserLanguageCreate, user: CurrentUser, session: Session
) -> UserLanguageOut:
    name = await language_name(session, body.language_code)
    existing = await session.scalar(
        select(UserLanguage.id).where(
            UserLanguage.user_id == user.id, UserLanguage.language_code == body.language_code
        )
    )
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'You already study this language')

    # The new language becomes current in the same transaction
    await clear_current(session, user)
    user_language = UserLanguage(
        user_id=user.id, language_code=body.language_code, level=body.level, is_current=True
    )
    session.add(user_language)
    await session.flush()
    await session.refresh(user_language)
    out = to_out(user_language, name)
    await session.commit()
    return out


@router.patch(
    '/{user_language_id}', response_model=UserLanguageOut, response_model_exclude_none=True
)
async def update_user_language(
    user_language_id: UUID, body: UserLanguageUpdate, user: CurrentUser, session: Session
) -> UserLanguageOut:
    user_language = await owned(session, user, user_language_id)
    if body.level is not None:
        user_language.level = body.level
    if body.gloss_view is not None:
        user_language.gloss_view = body.gloss_view
    if body.target_retention is not None:
        user_language.target_retention = Decimal(str(round(body.target_retention, 2)))
    await session.flush()
    out = to_out(user_language, await language_name(session, user_language.language_code))
    await session.commit()
    return out


@router.post(
    '/{user_language_id}/make-current', response_model=Me, response_model_exclude_none=True
)
async def make_current(user_language_id: UUID, user: CurrentUser, session: Session) -> Me:
    user_language = await owned(session, user, user_language_id)
    await clear_current(session, user)
    user_language.is_current = True
    await session.flush()
    me = await load_me(session, user)
    await session.commit()
    return me
