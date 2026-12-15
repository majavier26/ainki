import copy
import unicodedata
from typing import Any

import pytest
from pydantic import ValidationError

from app.gloss.contract import GlossedSentence


def utf16_slice(text: str, start: int, end: int) -> str:
    """What JavaScript's text.slice(start, end) gives back."""
    return text.encode('utf-16-le')[start * 2 : end * 2].decode('utf-16-le')


# 𠮷 is one code point but two UTF-16 units
YOSHINOYA: dict[str, Any] = {
    'text': '𠮷野家で食べた',
    'translation': 'I ate at Yoshinoya.',
    'segments': [
        {'id': 's1', 'gloss': 'Yoshinoya', 'words': [{'start': 0, 'end': 4, 'gloss': 'Yoshinoya'}]},
        {'id': 's2', 'gloss': 'at', 'words': [{'start': 4, 'end': 5, 'gloss': 'at'}]},
        {
            'id': 's3',
            'gloss': 'ate',
            'words': [{'start': 5, 'end': 8, 'gloss': 'ate', 'reading': 'たべた'}],
        },
    ],
}

# A discontinuous idiom group: echar de menos, with mucho (s3) between its words
IDIOM: dict[str, Any] = {
    'text': 'Le echo mucho de menos.',
    'translation': 'I miss him a lot.',
    'segments': [
        {'id': 's1', 'gloss': 'him', 'words': [{'start': 0, 'end': 2, 'gloss': 'him'}]},
        {
            'id': 's2',
            'gloss': 'I miss',
            'lexeme': 5120,
            'sense': 9,
            'feats': {'Mood': 'Ind', 'Tense': 'Pres'},
            'words': [
                {'start': 3, 'end': 7, 'gloss': 'throw', 'feats': {'Person': '1'}},
                {'start': 14, 'end': 16, 'gloss': 'of'},
                {'start': 17, 'end': 22, 'gloss': 'less'},
            ],
        },
        {'id': 's3', 'gloss': 'a lot', 'words': [{'start': 8, 'end': 13, 'gloss': 'a lot'}]},
    ],
}


def with_changes(example: dict[str, Any], change: Any) -> dict[str, Any]:
    data = copy.deepcopy(example)
    change(data)
    return data


def test_accepts_yoshinoya_and_counts_in_utf16_units() -> None:
    sentence = GlossedSentence.model_validate(YOSHINOYA)

    words = [w for s in sentence.segments for w in s.words]
    assert [utf16_slice(sentence.text, w.start, w.end) for w in words] == [
        '𠮷野家',
        'で',
        '食べた',
    ]


def test_accepts_a_split_idiom() -> None:
    sentence = GlossedSentence.model_validate(IDIOM)

    group = next(s for s in sentence.segments if s.id == 's2')
    assert (group.lexeme, group.sense) == (5120, 9)
    assert [utf16_slice(sentence.text, w.start, w.end) for w in group.words] == [
        'echo',
        'de',
        'menos',
    ]


@pytest.mark.parametrize(
    'name, data, message',
    [
        (
            'a word past the end of the text',
            with_changes(YOSHINOYA, lambda d: d['segments'][2]['words'][0].update(end=9)),
            'runs past the text',
        ),
        (
            'an invented key',
            with_changes(YOSHINOYA, lambda d: d['segments'][0]['words'][0].update(lemma='x')),
            'Extra inputs are not permitted',
        ),
        (
            'a duplicate segment id',
            with_changes(YOSHINOYA, lambda d: d['segments'][1].update(id='s1')),
            'segment ids must be unique',
        ),
        (
            'overlapping words',
            with_changes(YOSHINOYA, lambda d: d['segments'][1]['words'][0].update(start=3)),
            'overlaps another',
        ),
        (
            'text in NFD',
            {
                'text': unicodedata.normalize('NFD', 'andén'),
                'translation': 'platform',
                'segments': [
                    {
                        'id': 's1',
                        'gloss': 'platform',
                        'words': [{'start': 0, 'end': 5, 'gloss': 'platform'}],
                    }
                ],
            },
            'text must be NFC',
        ),
    ],
    ids=lambda v: v if isinstance(v, str) and ' ' in v else '',
)
def test_rejects(name: str, data: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        GlossedSentence.model_validate(data)


def contains_none(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, dict):
        return any(contains_none(v) for v in value.values())
    if isinstance(value, list):
        return any(contains_none(v) for v in value)
    return False


@pytest.mark.parametrize('example', [YOSHINOYA, IDIOM], ids=['yoshinoya', 'idiom'])
def test_stored_form_has_no_nulls(example: dict[str, Any]) -> None:
    dumped = GlossedSentence.model_validate(example).model_dump(exclude_none=True)

    assert not contains_none(dumped)
    assert 'lexeme' not in dumped['segments'][0]
