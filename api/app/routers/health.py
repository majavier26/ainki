from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=['health'])


class Health(BaseModel):
    status: Literal['ok']


@router.get('/health', response_model=Health, response_model_exclude_none=True)
async def health() -> Health:
    return Health(status='ok')
