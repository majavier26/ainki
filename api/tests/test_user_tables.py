from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, UserLanguage
from app.models.enums import Cefr
from tests.factories import make_user


async def test_duplicate_email_is_rejected(session: AsyncSession) -> None:
    await make_user(session)

    with pytest.raises(IntegrityError, match='uq_users_email'):
        await make_user(session, display_name='Someone else')


async def test_duplicate_user_language_is_rejected(session: AsyncSession) -> None:
    user = await make_user(session)
    session.add(UserLanguage(user_id=user.id, language_code='es', level=Cefr.A2))
    await session.flush()

    session.add(UserLanguage(user_id=user.id, language_code='es', level=Cefr.B1))
    with pytest.raises(IntegrityError, match='uq_user_languages_user_id_language_code'):
        await session.flush()


async def test_second_current_language_is_rejected(session: AsyncSession) -> None:
    user = await make_user(session)
    session.add(UserLanguage(user_id=user.id, language_code='es', level=Cefr.A2, is_current=True))
    await session.flush()

    session.add(UserLanguage(user_id=user.id, language_code='tr', level=Cefr.A1, is_current=True))
    with pytest.raises(IntegrityError, match='ix_user_languages_one_current'):
        await session.flush()


async def test_languages_that_are_not_current_can_coexist(session: AsyncSession) -> None:
    user = await make_user(session)
    session.add_all(
        [
            UserLanguage(user_id=user.id, language_code='es', level=Cefr.A2, is_current=True),
            UserLanguage(user_id=user.id, language_code='tr', level=Cefr.A1),
            UserLanguage(user_id=user.id, language_code='ja', level=Cefr.A1),
        ]
    )
    await session.flush()


async def test_deleting_a_user_deletes_their_languages(session: AsyncSession) -> None:
    user = await make_user(session)
    session.add(UserLanguage(user_id=user.id, language_code='es', level=Cefr.A2))
    await session.flush()

    await session.execute(delete(User).where(User.id == user.id))

    count = await session.scalar(
        select(func.count()).select_from(UserLanguage).where(UserLanguage.user_id == user.id)
    )
    assert count == 0


@pytest.mark.parametrize('retention', ['0.69', '0.98'])
async def test_target_retention_outside_range_is_rejected(
    session: AsyncSession, retention: str
) -> None:
    user = await make_user(session)
    session.add(
        UserLanguage(
            user_id=user.id,
            language_code='es',
            level=Cefr.A2,
            target_retention=Decimal(retention),
        )
    )
    with pytest.raises(IntegrityError, match='ck_user_languages_target_retention_range'):
        await session.flush()


@pytest.mark.parametrize('retention', ['0.70', '0.97'])
async def test_target_retention_at_the_bounds_is_accepted(
    session: AsyncSession, retention: str
) -> None:
    user = await make_user(session)
    session.add(
        UserLanguage(
            user_id=user.id,
            language_code='es',
            level=Cefr.A2,
            target_retention=Decimal(retention),
        )
    )
    await session.flush()
