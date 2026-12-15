from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding='utf-8', extra='ignore')

    # Optional until the story that uses them: the database (S0-02), sign-in (S0-03), Claude (S1)
    database_url: str | None = None
    test_database_url: str | None = None
    session_secret: str | None = None
    allowed_emails: str = ''
    anthropic_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
