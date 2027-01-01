"""The correction prompt (S1-04, LOCAL-0901): the model says whether a learner's message is
natural and, if not, lists the changes by word number, each tagged with a mistake type and a
rule. The server builds the better text from the changes. Change the version whenever the text
changes: every correction, and every grammar point it adds, records it."""

import json
from dataclasses import dataclass
from typing import Literal

from app.gloss.contract import Nfc, Strict
from app.gloss.tagging import Token
from app.models.enums import MISTAKE_CODES, MistakeCode

CORRECTION_PROMPT_VERSION = 'correction-v1'
# The template's SHA-256. tests/test_prompt_versions.py fails when the text changes without it:
# bump the version, then update this
CORRECTION_PROMPT_SHA256 = 'a711f8c6bda58f0ea8137fcb805104adf24774e5344614009dd021dff637229e'

CORRECTION_SYSTEM = """\
You check one message written by someone learning {language_name} at CEFR level {level}. \
Their own language is {gloss_language}.
Decide whether it is natural, correct {language_name}. If it is, say so and change nothing.
If not, list the changes that make it the most natural way to say the same thing at about the \
same level. Each change covers the fewest words it can; a rewrite of several words is one change.
Tag each change with one mistake type, and with the rule it breaks from the list you're given. \
Only when no listed rule fits, name a new rule, under an existing topic if one fits, or under a \
new topic.
Write a short note for each change, in {gloss_language}, that names the words involved.
Don't correct capital letters or the final punctuation mark. Don't rewrite a message that is \
already correct just to make it sound more advanced.
Refer to words by their numbers."""


# The answer. No dict fields: structured outputs need fixed keys.
class NewRule(Strict):
    topic: int | None = None  # an existing topic's id
    topic_name: Nfc | None = None  # a new topic, when none fits
    name: Nfc  # the rule


class Change(Strict):
    operation: Literal['missing', 'unnecessary', 'replaced']
    # The first word changed; for missing, the word the new words go before (n + 1 for the end)
    first: int
    last: int | None = None  # the last word changed; left out for missing
    replacement: Nfc = ''  # empty for unnecessary
    type: MistakeCode
    rule: int | None = None  # an existing rule's id
    new_rule: NewRule | None = None
    note: Nfc


class CorrectionAnswer(Strict):
    natural: bool
    changes: list[Change] = []


@dataclass(frozen=True)
class MessageWord:
    """One numbered word or punctuation mark of the message."""

    w: int  # 1, 2, 3… through the whole message
    text: str
    start: int  # Python str index in the message (code points)
    end: int
    token: Token | None  # the tagger's token, when the language has a tagger


@dataclass(frozen=True)
class OfferedRule:
    id: int
    name: str
    type: MistakeCode


@dataclass(frozen=True)
class OfferedTopic:
    id: int
    name: str
    # Left out (None) past the rule cut-off for a topic none of my corrections used (LOCAL-0907)
    rules: list[OfferedRule] | None


@dataclass(frozen=True)
class CorrectionRequest:
    """What was sent, kept so the answer can be checked against it."""

    system: str
    content: str  # the user turn: one JSON document
    words: list[MessageWord]
    topics: list[OfferedTopic]

    @property
    def topic_ids(self) -> set[int]:
        return {t.id for t in self.topics}

    @property
    def rules(self) -> dict[int, OfferedRule]:
        return {r.id: r for t in self.topics for r in t.rules or []}


def correction_system(*, language_name: str, level: str, gloss_language: str) -> str:
    return CORRECTION_SYSTEM.format(
        language_name=language_name, level=level, gloss_language=gloss_language
    )


def build_correction_request(
    *,
    language_name: str,
    level: str,
    gloss_language: str,
    words: list[MessageWord],
    topics: list[OfferedTopic],
    context: str | None = None,
) -> CorrectionRequest:
    document: dict[str, object] = {}
    if context:
        document['context'] = context
    document['message'] = {'words': [{'w': word.w, 'text': word.text} for word in words]}
    document['mistake_types'] = list(MISTAKE_CODES)
    document['topics'] = [_topic(topic) for topic in topics]
    return CorrectionRequest(
        system=correction_system(
            language_name=language_name, level=level, gloss_language=gloss_language
        ),
        content=json.dumps(document, ensure_ascii=False),
        words=words,
        topics=topics,
    )


def _topic(topic: OfferedTopic) -> dict[str, object]:
    out: dict[str, object] = {'topic': topic.id, 'name': topic.name}
    if topic.rules is not None:
        out['rules'] = [{'rule': r.id, 'name': r.name, 'type': r.type} for r in topic.rules]
    return out
