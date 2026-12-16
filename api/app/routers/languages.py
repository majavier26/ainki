from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser, Session
from app.models import Language
from app.schemas.languages import LanguageOut

router = APIRouter(prefix='/languages', tags=['languages'])


@router.get('', response_model=list[LanguageOut], response_model_exclude_none=True)
async def list_languages(_user: CurrentUser, session: Session) -> list[LanguageOut]:
    languages = await session.scalars(select(Language).order_by(Language.name))
    return [LanguageOut.model_validate(language, from_attributes=True) for language in languages]
