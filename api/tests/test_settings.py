import pytest
from pydantic import ValidationError

from app.settings import Settings

SECRET = 'test-secret-that-is-at-least-32-characters'


def settings_with(**values: str) -> Settings:
    return Settings(session_secret=SECRET, _env_file=None, **values)  # type: ignore[call-arg]


def test_the_provider_defaults_to_anthropic() -> None:
    assert Settings.model_fields['ai_provider'].default == 'anthropic'


def test_an_unknown_provider_is_refused() -> None:
    with pytest.raises(ValidationError, match='ai_provider'):
        settings_with(ai_provider='gemini')


def test_openai_with_a_claude_model_is_refused() -> None:
    with pytest.raises(ValidationError, match='CHAT_MODEL is a Claude model'):
        settings_with(ai_provider='openai', chat_model='claude-haiku-5-5')


def test_openai_with_an_openai_model_is_accepted() -> None:
    settings = settings_with(
        ai_provider='openai',
        chat_model='gpt-test-mini',
        gloss_model='gpt-test-mini',
        correction_model='gpt-test-mini',
    )
    assert settings.ai_provider == 'openai'


def test_openai_with_a_claude_gloss_model_is_refused() -> None:
    with pytest.raises(ValidationError, match='GLOSS_MODEL is a Claude model'):
        settings_with(ai_provider='openai', chat_model='gpt-test-mini')


def test_openai_with_a_claude_correction_model_is_refused() -> None:
    with pytest.raises(ValidationError, match='CORRECTION_MODEL is a Claude model'):
        settings_with(ai_provider='openai', chat_model='gpt-test-mini', gloss_model='gpt-test-mini')
