from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def make_user(session: AsyncSession, **overrides: Any) -> User:
    fields: dict[str, Any] = {
        'email': 'ian@example.com',
        'display_name': 'Ian',
        'timezone': 'Asia/Manila',
        **overrides,
    }
    user = User(**fields)
    session.add(user)
    await session.flush()
    return user
