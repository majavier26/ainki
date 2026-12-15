from fastapi import APIRouter

from app.auth import CurrentUser, Session
from app.me import load_me
from app.schemas.me import Me, MeUpdate

router = APIRouter(prefix='/me', tags=['me'])


@router.get('', response_model=Me, response_model_exclude_none=True)
async def get_me(user: CurrentUser, session: Session) -> Me:
    return await load_me(session, user)


@router.patch('', response_model=Me, response_model_exclude_none=True)
async def update_me(body: MeUpdate, user: CurrentUser, session: Session) -> Me:
    if body.timezone is not None:
        user.timezone = body.timezone
    if body.display_name is not None:
        user.display_name = body.display_name
    await session.flush()
    me = await load_me(session, user)
    await session.commit()
    return me
