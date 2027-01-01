"""The chat partner's prompt. Change CHAT_PROMPT_VERSION whenever the text changes: every
partner message records the version that wrote it."""

from collections.abc import Sequence

from app.llm import ChatTurn
from app.models import Message
from app.models.enums import MessageRole

CHAT_PROMPT_VERSION = 'chat-v1'
# The template's SHA-256. tests/test_prompt_versions.py fails when the text changes without it:
# bump the version, then update this
CHAT_PROMPT_SHA256 = '1cdbacae3eb53742fb9dd272af1ab990f22df6df8a3f67582ff938a2e2f1dbbc'
HISTORY_LIMIT = 20

CHAT_SYSTEM_TEMPLATE = """\
You are a warm, natural conversation partner for someone learning {language_name} \
at CEFR level {level}.
This is a free conversation. Follow the learner's lead and be curious about them.
Write only in {language_name}: one to three short sentences pitched at {level}, \
usually ending with a question.
Don't point out the learner's mistakes. Another part of the app does that."""


def chat_system_prompt(language_name: str, level: str) -> str:
    return CHAT_SYSTEM_TEMPLATE.format(language_name=language_name, level=level)


def chat_history(messages: Sequence[Message]) -> list[ChatTurn]:
    """Turns messages (oldest first) into the model's turns. Neighbouring messages from the same
    role become one turn, which happens when a reply failed and the learner wrote again. The
    history must start with the learner, so any partner turns before the first learner turn
    are dropped."""
    turns: list[tuple[MessageRole, list[str]]] = []
    for message in messages:
        if turns and turns[-1][0] == message.role:
            turns[-1][1].append(message.body)
        else:
            turns.append((message.role, [message.body]))
    while turns and turns[0][0] != MessageRole.learner:
        turns.pop(0)
    return [
        {
            'role': 'user' if role == MessageRole.learner else 'assistant',
            'content': '\n\n'.join(bodies),
        }
        for role, bodies in turns
    ]
