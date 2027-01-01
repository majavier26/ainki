"""Step 1 of the gloss job (LOCAL-0701): split a reply into sentences and tag every word.

One tagger per language behind the Tagger interface. Spanish uses spaCy; every language without
a tagger falls back to the model (LLMTagger), which gives base forms, parts of speech and grammar
but no parse."""

from dataclasses import dataclass
from typing import Literal, Protocol

from app.llm import LLM


class TagError(Exception):
    """The tagger's answer doesn't fit the text. Counts as a gloss failure (LOCAL-0705)."""


@dataclass(frozen=True)
class Token:
    i: int  # 0, 1, 2… within the sentence
    text: str
    start: int  # Python str index in the sentence (code points). UTF-16 comes in LOCAL-0707
    end: int
    lemma: str  # NFC
    upos: str  # one of the 17 UD tags
    feats: dict[str, str]  # {'Mood': 'Ind', 'Tense': 'Pres'}
    head: int | None  # the i of its head in the parse; None for the root, or with no parse
    dep: str | None  # the UD relation to its head ('det', 'obj', 'expl:pv'…); None with no parse


@dataclass(frozen=True)
class TaggedSentence:
    text: str  # exactly as it appears in the message
    tokens: list[Token]
    parsed: bool  # True when head and dep are filled (spaCy), False for the model fallback


class Tagger(Protocol):
    found_by: Literal['tagger', 'claude']

    async def tag(self, text: str) -> list[TaggedSentence]: ...


def local_tagger_for(language_code: str) -> Tagger | None:
    """The language's own tagger, which costs no model call: spaCy for Spanish. None for a
    language without one. The correction job (S1-04) uses only this."""
    if language_code == 'es':
        from app.gloss.taggers.spacy_es import spanish_tagger

        return spanish_tagger()
    return None


def tagger_for(language_code: str, language_name: str, llm: LLM, model: str) -> Tagger:
    """The tagger for a language: spaCy for Spanish, the model for every other language."""
    local = local_tagger_for(language_code)
    if local is not None:
        return local
    from app.gloss.taggers.llm_fallback import LLMTagger

    return LLMTagger(llm, model=model, language_name=language_name)
