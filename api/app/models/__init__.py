# Import every model here so Base.metadata knows them (Alembic reads it)
from app.models.base import Base
from app.models.language import Language
from app.models.user import User, UserLanguage

__all__ = ['Base', 'Language', 'User', 'UserLanguage']
