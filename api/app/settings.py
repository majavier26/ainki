from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding='utf-8', extra='ignore')

    database_url: str | None = None
    test_database_url: str | None = None
    # Signs the session cookie. Long and random: see api/.env.example
    session_secret: str = Field(min_length=32)
    # Send the cookie over HTTPS only. False in dev, true once deployed
    cookie_secure: bool = False
    # Comma-separated emails that may create an account
    allowed_emails: str = ''
    # Claude API key, used only by the API. Chat answers 503 without it
    anthropic_api_key: str | None = None
    # The model each job uses (Q4). claude-sonnet-5-5 is the stronger choice for chat
    chat_model: str = 'claude-haiku-5-5'

    @property
    def allowed_email_set(self) -> frozenset[str]:
        return frozenset(e.strip().lower() for e in self.allowed_emails.split(',') if e.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # the fields come from the environment
