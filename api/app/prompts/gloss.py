"""The gloss prompt (LOCAL-0702): the model adds meaning only. The words and groups come from
the tagger and the grouping rules; the model picks each word's meaning, writes the glosses and
the translation, answers by word number, and may correct a base form or join neighbouring
groups into a fixed expression. Change the version whenever the text changes."""

import json
from dataclasses import dataclass

from app.gloss.contract import Nfc, Strict
from app.gloss.grouping import is_word
from app.gloss.tagging import TaggedSentence, Token

GLOSS_PROMPT_VERSION = 'gloss-v1'
# The template's SHA-256. tests/test_prompt_versions.py fails when the text changes without it:
# bump the version, then update this
GLOSS_PROMPT_SHA256 = '6258473c52bf5aad31f0842f8a3c5fb1c4b95160db9c5f4458e93e09917d7a52'

GLOSS_SYSTEM = """You add meaning to {language_name} sentences that are already split into words \
and groups, for someone learning at {level} whose language is {gloss_language}.
For every word, give its meaning in this sentence: pick one of the meanings offered for its base \
form, or write a new one. Give each word a literal gloss too, for a word-by-word reading.
For every group, write its meaning in this sentence. An inflected verb can add its plain meaning \
after a semicolon: "will accompany you; accompany".
Keep the groups you are given. You may join neighbouring groups only when together they are a \
fixed expression, such as "por favor" or "ahora mismo".
If a base form is wrong, give the right one. Never change a word's text or split a group.
Refer to every word by its number. Translate each sentence naturally."""


# The answer. No dict fields: structured outputs need fixed keys.
class NewSense(Strict):
    glosses: list[Nfc]  # 1 to 4 base forms in the gloss language, most common first


class GlossWord(Strict):
    w: int  # a word number from the request
    gloss: Nfc  # this word alone, for Word by word
    sense: int | None = None  # one of the senses offered for this word's lemma
    new_sense: NewSense | None = None  # when no offered sense fits, or the word is unknown
    lemma: Nfc | None = None  # only when the tagger's base form is wrong


class GlossGroup(Strict):
    words: list[int]  # a group from the request, or neighbouring groups joined whole
    gloss: Nfc  # the group's meaning in this sentence


class GlossSentence(Strict):
    position: int
    translation: Nfc
    words: list[GlossWord]
    groups: list[GlossGroup]


class GlossAnswer(Strict):
    sentences: list[GlossSentence]


def lookup_upos(upos: str) -> str:
    """AUX is looked up as VERB, so ser and estar find one entry whichever way they're tagged."""
    return 'VERB' if upos == 'AUX' else upos


@dataclass(frozen=True)
class KnownSense:
    sense: int
    glosses: list[str]


@dataclass(frozen=True)
class KnownLexeme:
    """A dictionary entry offered to the model, from the lookup in LOCAL-0703."""

    lemma: str
    upos: str  # as looked up: never AUX
    senses: list[KnownSense]


@dataclass(frozen=True)
class SentenceToGloss:
    tagged: TaggedSentence
    groups: list[list[Token]]  # from group_words


@dataclass(frozen=True)
class RequestWord:
    w: int
    sentence: int  # index into the request's sentences
    token: Token


@dataclass(frozen=True)
class GlossRequest:
    """What was sent, kept so the answer can be checked against it."""

    system: str
    content: str  # the user turn: one JSON document
    sentences: list[SentenceToGloss]
    words: dict[int, RequestWord]  # by word number, running through the whole reply
    groups: list[list[list[int]]]  # per sentence, the groups as word numbers, in order
    known: list[KnownLexeme]

    def position(self, index: int) -> int:
        return index + 1


def gloss_system(*, language_name: str, level: str, gloss_language: str) -> str:
    return GLOSS_SYSTEM.format(
        language_name=language_name, level=level, gloss_language=gloss_language
    )


def build_gloss_request(
    *,
    language_name: str,
    level: str,
    gloss_language: str,
    sentences: list[SentenceToGloss],
    known: list[KnownLexeme],
    context: str | None = None,
) -> GlossRequest:
    words: dict[int, RequestWord] = {}
    number: dict[tuple[int, int], int] = {}
    for s, sentence in enumerate(sentences):
        for token in sentence.tagged.tokens:
            if is_word(token):
                w = len(words) + 1
                words[w] = RequestWord(w, s, token)
                number[(s, token.i)] = w
    groups = [
        [[number[(s, t.i)] for t in group] for group in sentence.groups]
        for s, sentence in enumerate(sentences)
    ]
    document: dict[str, object] = {
        'language': language_name,
        'level': level,
        'gloss_language': gloss_language,
    }
    if context:
        document['context'] = context
    document['sentences'] = [
        {
            'position': s + 1,
            'text': sentence.tagged.text,
            'words': [
                {
                    'w': ref.w,
                    'text': ref.token.text,
                    'lemma': ref.token.lemma,
                    'upos': ref.token.upos,
                }
                for ref in words.values()
                if ref.sentence == s
            ],
            'groups': groups[s],
        }
        for s, sentence in enumerate(sentences)
    ]
    document['known'] = [
        {
            'lemma': lexeme.lemma,
            'upos': lexeme.upos,
            'senses': [{'sense': k.sense, 'glosses': k.glosses} for k in lexeme.senses],
        }
        for lexeme in known
    ]
    return GlossRequest(
        system=gloss_system(
            language_name=language_name, level=level, gloss_language=gloss_language
        ),
        content=json.dumps(document, ensure_ascii=False, indent=1),
        sentences=sentences,
        words=words,
        groups=groups,
        known=known,
    )
