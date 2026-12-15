from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.auth import Session, hash_password, sign_in_session, verify_password
from app.me import load_me
from app.models import User
from app.schemas.me import Me, SignIn, SignUp
from app.settings import Settings, get_settings

router = APIRouter(prefix='/auth', tags=['auth'])

WRONG_CREDENTIALS = 'Wrong email or password'


@router.post(
    '/sign-up',
    status_code=status.HTTP_201_CREATED,
    response_model=Me,
    response_model_exclude_none=True,
)
async def sign_up(
    body: SignUp,
    request: Request,
    session: Session,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Me:
    if body.email not in settings.allowed_email_set:
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'This email may not create an account')

    user = User(
        email=body.email,
        display_name=body.display_name,
        timezone=body.timezone,
        password_hash=hash_password(body.password),
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, 'That email already has an account') from None
    await session.refresh(user)
    me = await load_me(session, user)
    await session.commit()

    sign_in_session(request, user)
    return me


@router.post('/sign-in', response_model=Me, response_model_exclude_none=True)
async def sign_in(body: SignIn, request: Request, session: Session) -> Me:
    user = await session.scalar(select(User).where(User.email == body.email))
    # Verify even when the email is unknown (against a dummy hash), so timing reveals nothing
    password_ok = verify_password(body.password, user.password_hash if user else None)
    if user is None or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, WRONG_CREDENTIALS)

    sign_in_session(request, user)
    return await load_me(session, user)


@router.post('/sign-out', status_code=status.HTTP_204_NO_CONTENT)
async def sign_out(request: Request) -> Response:
    request.session.clear()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
