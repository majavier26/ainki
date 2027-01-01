"""The tagger for every language without one of its own: the model gives the sentences, base
forms, parts of speech and grammar. It gives text, never positions: the server finds each
sentence in the message and each token in its sentence, and refuses an answer that doesn't fit.
There's no parse, so every word becomes its own group until the gloss step marks an expression."""

import unicodedata
from typing import Literal

from app.gloss.contract import Strict
from app.gloss.tagging import TagError, TaggedSentence, Token
from app.llm import LLM
from app.prompts.tag import tag_request, tag_system

Upos = Literal[
    'ADJ', 'ADP', 'ADV', 'AUX', 'CCONJ', 'DET', 'INTJ', 'NOUN', 'NUM',
    'PART', 'PRON', 'PROPN', 'PUNCT', 'SCONJ', 'SYM', 'VERB', 'X',
]  # fmt: skip


class TagToken(Strict):
    text: str
    lemma: str
    upos: Upos
    feats: list[str]  # ['Case=Acc', 'Number=Plur']: no dict, structured outputs need fixed keys


class TagSentence(Strict):
    text: str
    tokens: list[TagToken]


class TagAnswer(Strict):
    sentences: list[TagSentence]


def _nfc(text: str) -> str:
    return unicodedata.normalize('NFC', text)


class LLMTagger:
    found_by: Literal['tagger', 'claude'] = 'claude'

    def __init__(self, llm: LLM, *, model: str, language_name: str) -> None:
        self._llm = llm
        self._model = model
        self._language_name = language_name

    async def tag(self, text: str) -> list[TaggedSentence]:
        answer = await self._llm.parse(
            model=self._model,
            system=tag_system(self._language_name),
            messages=[{'role': 'user', 'content': tag_request(self._language_name, text)}],
            output_format=TagAnswer,
            max_tokens=8000,
            effort='low',
        )
        return place(_nfc(text), answer)


def place(text: str, answer: TagAnswer) -> list[TaggedSentence]:
    """Finds the model's sentences in the text and its tokens in each sentence, in order."""
    sentences: list[TaggedSentence] = []
    cursor = 0
    for tagged in answer.sentences:
        sentence_text = _nfc(tagged.text).strip()
        if not sentence_text:
            raise TagError('A sentence is empty')
        found = text.find(sentence_text, cursor)
        if found < 0:
            raise TagError(f'Sentence not in the text: {sentence_text!r}')
        cursor = found + len(sentence_text)
        sentences.append(
            TaggedSentence(text=sentence_text, tokens=_tokens(sentence_text, tagged), parsed=False)
        )
    return sentences


def _tokens(sentence_text: str, tagged: TagSentence) -> list[Token]:
    tokens: list[Token] = []
    cursor = 0
    for i, token in enumerate(tagged.tokens):
        token_text = _nfc(token.text)
        start = sentence_text.find(token_text, cursor) if token_text else -1
        if start < 0:
            raise TagError(f'Token not in its sentence: {token_text!r} in {sentence_text!r}')
        cursor = start + len(token_text)
        tokens.append(
            Token(
                i=i,
                text=token_text,
                start=start,
                end=cursor,
                lemma=_nfc(token.lemma),
                upos=token.upos,
                feats=_feats(token.feats),
                head=None,
                dep=None,
            )
        )
    return tokens


def _feats(pairs: list[str]) -> dict[str, str]:
    feats: dict[str, str] = {}
    for pair in pairs:
        if pair.count('=') != 1:
            raise TagError(f'A feature is not Name=Value: {pair!r}')
        name, value = (part.strip() for part in pair.split('='))
        if not name or not value:
            raise TagError(f'A feature is not Name=Value: {pair!r}')
        feats[name] = value
    return feats
