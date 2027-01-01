"""LOCAL-0905: a prompt's text can't change without its version. Each prompt module pins its
template's SHA-256 next to its version; change the text and this fails until both are updated."""

import hashlib

import pytest

from app.prompts import chat, correction, gloss, tag

PROMPTS = [
    ('chat', chat.CHAT_SYSTEM_TEMPLATE, chat.CHAT_PROMPT_VERSION, chat.CHAT_PROMPT_SHA256),
    ('gloss', gloss.GLOSS_SYSTEM, gloss.GLOSS_PROMPT_VERSION, gloss.GLOSS_PROMPT_SHA256),
    ('tag', tag.TAG_SYSTEM, tag.TAG_PROMPT_VERSION, tag.TAG_PROMPT_SHA256),
    (
        'correction',
        correction.CORRECTION_SYSTEM,
        correction.CORRECTION_PROMPT_VERSION,
        correction.CORRECTION_PROMPT_SHA256,
    ),
]

# The versions these hashes belong to. A new version means a new hash: update both together
VERSIONS = {'chat': 'chat-v1', 'gloss': 'gloss-v1', 'tag': 'tag-v1', 'correction': 'correction-v1'}


def check_pinned(name: str, template: str, version: str, pinned: str) -> None:
    digest = hashlib.sha256(template.encode('utf-8')).hexdigest()
    assert digest == pinned, (
        f'The {name} prompt changed: bump its version ({version}), then pin the new hash {digest}'
    )


@pytest.mark.parametrize(('name', 'template', 'version', 'pinned'), PROMPTS)
def test_the_template_matches_its_pinned_hash(
    name: str, template: str, version: str, pinned: str
) -> None:
    check_pinned(name, template, version, pinned)
    assert version == VERSIONS[name]


def test_changing_a_template_without_its_version_fails() -> None:
    with pytest.raises(AssertionError, match='bump its version'):
        check_pinned(
            'correction',
            correction.CORRECTION_SYSTEM + ' Be brief.',
            correction.CORRECTION_PROMPT_VERSION,
            correction.CORRECTION_PROMPT_SHA256,
        )
