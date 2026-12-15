from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User

password_hash = PasswordHash.recommended()

# Verified against when the email is unknown, so a wrong email takes as long as a wrong password
_DUMMY_HASH = password_hash.hash('dummy password that never matches')

SESSION_KEY = 'user_id'


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    if hashed is None:
        password_hash.verify(password, _DUMMY_HASH)
        return False
    return password_hash.verify(password, hashed)


def sign_in_session(request: Request, user: User) -> None:
    request.session.clear()
    request.session[SESSION_KEY] = str(user.id)


async def current_user(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> User:
    raw = request.session.get(SESSION_KEY)
    try:
        user = await session.get(User, UUID(raw)) if raw else None
    except ValueError:
        user = None
    if user is None:
        request.session.clear()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, 'Not signed in')
    return user


CurrentUser = Annotated[User, Depends(current_user)]
Session = Annotated[AsyncSession, Depends(get_session)]
