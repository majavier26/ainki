"""spaCy's es_core_news_md for Spanish. The small model misreads chat text, so it's the medium
one. The model is loaded once, the first time it's used, and every call runs in a thread,
because parsing is CPU work that would otherwise block the event loop."""

import asyncio
import unicodedata
from functools import cache
from typing import Any, Literal

from app.gloss.tagging import TaggedSentence, Token

MODEL = 'es_core_news_md'


class SpacyTagger:
    found_by: Literal['tagger', 'claude'] = 'tagger'

    def __init__(self, model: str) -> None:
        self._model = model
        self._nlp: Any = None
        self._lock = asyncio.Lock()

    async def _pipeline(self) -> Any:
        async with self._lock:
            if self._nlp is None:
                import spacy

                self._nlp = await asyncio.to_thread(spacy.load, self._model)
        return self._nlp

    async def tag(self, text: str) -> list[TaggedSentence]:
        nlp = await self._pipeline()
        doc = await asyncio.to_thread(nlp, text)
        return [s for s in (_sentence(span) for span in doc.sents) if s is not None]


def _sentence(span: Any) -> TaggedSentence | None:
    raw = span.text
    text = raw.strip()
    if not text:
        return None
    offset = span.start_char + (len(raw) - len(raw.lstrip()))
    end = offset + len(text)
    # Only the tokens inside the stripped text, renumbered from 0
    kept = [t for t in span if t.idx >= offset and t.idx + len(t.text) <= end]
    number = {t.i: n for n, t in enumerate(kept)}
    tokens = [
        Token(
            i=n,
            text=t.text,
            start=t.idx - offset,
            end=t.idx - offset + len(t.text),
            lemma=_lemma(t),
            upos=t.pos_,
            feats=t.morph.to_dict(),
            head=None if t.head.i == t.i else number.get(t.head.i),
            dep=t.dep_ or None,
        )
        for n, t in enumerate(kept)
    ]
    return TaggedSentence(text=text, tokens=tokens, parsed=True)


def _lemma(token: Any) -> str:
    """spaCy gives a verb with a pronoun attached the lemma of both (`sacarlo`: `sacar él`).
    The word's base form is the verb's."""
    lemma = unicodedata.normalize('NFC', token.lemma_)
    return lemma.split(' ')[0] if token.pos_ in {'VERB', 'AUX'} else lemma


@cache
def spanish_tagger() -> SpacyTagger:
    """One tagger for the whole process, so the model is loaded once."""
    return SpacyTagger(MODEL)
