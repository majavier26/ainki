"""LOCAL-0707. The rule tests use hand-built parses, so they need no model. The last tests use
the real es_core_news_md, pinned in pyproject.toml."""

from typing import Any

import pytest

from app.gloss.grouping import (
    article,
    clitic,
    compound_tense,
    emphatic_subject,
    group_words,
    intensifier,
    ir_a,
    negation,
    personal_a,
    utf16_offset,
)
from app.gloss.taggers.spacy_es import spanish_tagger
from app.gloss.tagging import TaggedSentence, Token


def parse(*words: tuple[Any, ...], parsed: bool = True) -> TaggedSentence:
    """Each word: (text, upos, dep, head, lemma=text, feats='')."""
    tokens: list[Token] = []
    cursor = 0
    for i, (text, upos, dep, head, *rest) in enumerate(words):
        lemma = rest[0] if rest else text.lower()
        feats_text = rest[1] if len(rest) > 1 else ''
        feats = dict(f.split('=') for f in feats_text.split('|') if f)
        tokens.append(Token(i, text, cursor, cursor + len(text), lemma, upos, feats, head, dep))
        cursor += len(text) + 1
    return TaggedSentence(' '.join(w[0] for w in words), tokens, parsed)


def texts(sentence: TaggedSentence) -> list[str]:
    return [' '.join(t.text for t in group) for group in group_words(sentence)]


OBJ = 'Case=Acc|PronType=Prs|PrepCase=Npr'


def test_article_joins_an_article_to_its_noun_but_not_a_possessive() -> None:
    s = parse(('Dime', 'VERB', 'ROOT', None), ('la', 'DET', 'det', 2, 'el', 'PronType=Art'),
              ('verdad', 'NOUN', 'obj', 0))  # fmt: skip
    assert article(s, s.tokens[1]) == 2
    s = parse(
        ('mi', 'DET', 'det', 1, 'mi', 'Poss=Yes|PronType=Prs'), ('hermano', 'NOUN', 'ROOT', None)
    )
    assert article(s, s.tokens[0]) is None


def test_clitic_joins_an_object_pronoun_but_not_a_stressed_one() -> None:
    s = parse(('te', 'PRON', 'obj', 1, 'tú', OBJ), ('acompañe', 'VERB', 'ROOT', None))
    assert clitic(s, s.tokens[0]) == 1
    s = parse(('Se', 'PRON', 'expl:pv', 1, 'él', 'Case=Acc|PronType=Prs|Reflex=Yes'),
              ('enojaría', 'VERB', 'ROOT', None))  # fmt: skip
    assert clitic(s, s.tokens[0]) == 1
    s = parse(('Lo', 'VERB', 'ROOT', None, 'hacer'), ('a', 'ADP', 'case', 2),
              ('él', 'PRON', 'obj', 0, 'él', 'Case=Acc|PronType=Prs|PrepCase=Pre'))  # fmt: skip
    assert clitic(s, s.tokens[2]) is None


def test_negation_joins_no_before_its_verb_but_not_after() -> None:
    s = parse(('No', 'ADV', 'advmod', 1, 'no', 'Polarity=Neg'), ('intentes', 'VERB', 'ROOT', None))
    assert negation(s, s.tokens[0]) == 1
    s = parse(('Dije', 'VERB', 'ROOT', None, 'decir'), ('que', 'SCONJ', 'mark', 2),
              ('no', 'ADV', 'advmod', 0, 'no', 'Polarity=Neg'))  # fmt: skip
    assert negation(s, s.tokens[2]) is None


def test_emphatic_subject_joins_a_subject_pronoun_after_a_verb_but_not_before() -> None:
    s = parse(('sacarlo', 'VERB', 'ROOT', None, 'sacar'),
              ('tú', 'PRON', 'obj', 0, 'tú', 'Case=Nom|PronType=Prs'))  # fmt: skip
    assert emphatic_subject(s, s.tokens[1]) == 0
    s = parse(
        ('Tú', 'PRON', 'nsubj', 1, 'tú', 'Case=Nom|PronType=Prs'), ('sabes', 'VERB', 'ROOT', None)
    )
    assert emphatic_subject(s, s.tokens[0]) is None


def test_personal_a_joins_a_before_a_person_but_not_before_a_place() -> None:
    s = parse(('llamar', 'VERB', 'ROOT', None), ('a', 'ADP', 'case', 2),
              ('alguien', 'PRON', 'obj', 0, 'alguien', 'PronType=Ind'))  # fmt: skip
    assert personal_a(s, s.tokens[1]) == 2
    s = parse(('ve', 'VERB', 'ROOT', None, 'ir'), ('a', 'ADP', 'case', 2),
              ('urgencias', 'NOUN', 'obj', 0, 'urgencia'))  # fmt: skip
    assert personal_a(s, s.tokens[1]) is None


def test_intensifier_joins_que_before_an_adjective_but_not_before_a_noun() -> None:
    s = parse(('Qué', 'PRON', 'nmod', 1), ('bonito', 'ADJ', 'ROOT', None))
    assert intensifier(s, s.tokens[0]) == 1
    s = parse(('Qué', 'DET', 'det', 1), ('hora', 'NOUN', 'ROOT', None))
    assert intensifier(s, s.tokens[0]) is None


def test_compound_tense_joins_haber_to_a_participle_but_not_to_an_infinitive() -> None:
    s = parse(
        ('He', 'AUX', 'aux', 1, 'haber'), ('comido', 'VERB', 'ROOT', None, 'comer', 'VerbForm=Part')
    )
    assert compound_tense(s, s.tokens[0]) == 1
    s = parse(('Hay', 'AUX', 'aux', 2, 'haber'), ('que', 'SCONJ', 'mark', 2),
              ('comer', 'VERB', 'ROOT', None, 'comer', 'VerbForm=Inf'))  # fmt: skip
    assert compound_tense(s, s.tokens[0]) is None


def test_ir_a_joins_a_to_ir_before_an_infinitive_but_not_before_a_noun() -> None:
    s = parse(('vas', 'AUX', 'aux', 2, 'ir'), ('a', 'ADP', 'mark', 2),
              ('ver', 'VERB', 'ROOT', None, 'ver', 'VerbForm=Inf'))  # fmt: skip
    assert ir_a(s, s.tokens[1]) == 0
    s = parse(('Vas', 'AUX', 'aux', 2, 'vas', 'VerbForm=Inf'), ('a', 'ADP', 'mark', 2),
              ('verlos', 'VERB', 'ROOT', None, 'ver', 'VerbForm=Inf'))  # fmt: skip
    assert ir_a(s, s.tokens[1]) == 0
    s = parse(
        ('voy', 'VERB', 'ROOT', None, 'ir'), ('a', 'ADP', 'case', 2), ('casa', 'NOUN', 'obl', 0)
    )
    assert ir_a(s, s.tokens[1]) is None


def test_a_join_that_would_leave_a_hole_does_not_happen() -> None:
    s = parse(('No', 'ADV', 'advmod', 4, 'no', 'Polarity=Neg'),
              ('te', 'PRON', 'iobj', 4, 'tú', 'Case=Dat|PronType=Prs|PrepCase=Npr'),
              ('lo', 'PRON', 'obj', 4, 'él', OBJ),
              ('puedo', 'AUX', 'aux', 4, 'poder'),
              ('decir', 'VERB', 'ROOT', None, 'decir', 'VerbForm=Inf'))  # fmt: skip
    assert texts(s) == ['No', 'te', 'lo', 'puedo', 'decir']


def test_joins_chain_until_nothing_more_joins() -> None:
    s = parse(('No', 'ADV', 'advmod', 3, 'no', 'Polarity=Neg'), ('lo', 'PRON', 'obj', 3, 'él', OBJ),
              ('he', 'AUX', 'aux', 3, 'haber'),
              ('comido', 'VERB', 'ROOT', None, 'comer', 'VerbForm=Part'))  # fmt: skip
    assert texts(s) == ['No lo he comido']


def test_a_sentence_without_a_parse_is_one_word_per_group_and_punctuation_is_left_out() -> None:
    s = parse(('No', 'ADV', None, None, 'no', 'Polarity=Neg'), ('intentes', 'VERB', None, None),
              ('.', 'PUNCT', None, None), parsed=False)  # fmt: skip
    assert texts(s) == ['No', 'intentes']


@pytest.mark.parametrize(
    ('sentence', 'groups'),
    [
        ('Eso es muy serio.', ['Eso', 'es', 'muy', 'serio']),
        (
            'Por favor ve a urgencias ahora mismo.',
            ['Por', 'favor', 've', 'a', 'urgencias', 'ahora', 'mismo'],
        ),
        ('Puedes llamar a alguien.', ['Puedes', 'llamar', 'a alguien']),
        ('No intentes sacarlo tú.', ['No intentes', 'sacarlo tú']),
        ('No lo he comido.', ['No lo he comido']),
        ('¿Cuándo los vas a ver?', ['Cuándo', 'los', 'vas a', 'ver']),
        ('Vas a verlos.', ['Vas a', 'verlos']),
        ('¡Qué bonito!', ['Qué bonito']),
        ('Quiero que te acompañe.', ['Quiero', 'que', 'te acompañe']),
    ],
)
async def test_real_model_groups(sentence: str, groups: list[str]) -> None:
    (tagged,) = await spanish_tagger().tag(sentence)
    assert texts(tagged) == groups


def test_utf16_offset_counts_astral_characters_as_two_units() -> None:
    assert utf16_offset('𠮷野家で食べた', 1) == 2
    assert utf16_offset('𠮷野家で食べた', 3) == 4
    assert utf16_offset('¿Qué?', 5) == 5


def test_negation_climbs_from_a_pronoun_to_the_verb() -> None:
    s = parse(('No', 'ADV', 'advmod', 1, 'no', 'Polarity=Neg'), ('lo', 'PRON', 'obj', 2, 'él', OBJ),
              ('quiero', 'VERB', 'ROOT', None, 'querer'))  # fmt: skip
    assert negation(s, s.tokens[0]) == 2
