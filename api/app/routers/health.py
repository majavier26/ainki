from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session

router = APIRouter(tags=['health'])


class Health(BaseModel):
    status: Literal['ok']
    db: Literal['ok']


@router.get('/health', response_model=Health, response_model_exclude_none=True)
async def health(session: Annotated[AsyncSession, Depends(get_session)]) -> Health:
    await session.execute(text('select 1'))
    return Health(status='ok', db='ok')
