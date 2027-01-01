"""LOCAL-0702: the gloss request, and the rules the server checks in the answer."""

import json

import pytest
from openai.lib._pydantic import to_strict_json_schema

from app.gloss.checks import GlossRuleError, check_answer
from app.gloss.grouping import group_words
from app.gloss.taggers.llm_fallback import TagAnswer
from app.prompts.gloss import (
    GlossAnswer,
    GlossGroup,
    GlossRequest,
    GlossSentence,
    GlossWord,
    KnownLexeme,
    KnownSense,
    NewSense,
    SentenceToGloss,
    build_gloss_request,
)
from tests.test_grouping import parse

NEG = 'Polarity=Neg'
NOM = 'Case=Nom|PronType=Prs'

# No intentes sacarlo tú. Por favor.
FIRST = parse(('No', 'ADV', 'advmod', 1, 'no', NEG), ('intentes', 'VERB', 'ROOT', None, 'intentar'),
              ('sacarlo', 'VERB', 'xcomp', 1, 'sacar'), ('tú', 'PRON', 'obj', 2, 'tú', NOM),
              ('.', 'PUNCT', 'punct', 1))  # fmt: skip
SECOND = parse(('Por', 'ADP', 'advmod', None, 'por'), ('favor', 'NOUN', 'fixed', 0, 'favor'),
               ('.', 'PUNCT', 'punct', 0))  # fmt: skip
KNOWN = [KnownLexeme('intentar', 'VERB', [KnownSense(88, ['try'])])]


def request() -> GlossRequest:
    return build_gloss_request(
        language_name='Spanish',
        level='B1',
        gloss_language='English',
        sentences=[SentenceToGloss(s, group_words(s)) for s in (FIRST, SECOND)],
        known=KNOWN,
        context='Tengo que ir al hospital, me duele mucho.',
    )


def test_the_request_numbers_words_across_the_whole_reply() -> None:
    document = json.loads(request().content)

    assert document == {
        'language': 'Spanish',
        'level': 'B1',
        'gloss_language': 'English',
        'context': 'Tengo que ir al hospital, me duele mucho.',
        'sentences': [
            {
                'position': 1,
                'text': 'No intentes sacarlo tú .',
                'words': [
                    {'w': 1, 'text': 'No', 'lemma': 'no', 'upos': 'ADV'},
                    {'w': 2, 'text': 'intentes', 'lemma': 'intentar', 'upos': 'VERB'},
                    {'w': 3, 'text': 'sacarlo', 'lemma': 'sacar', 'upos': 'VERB'},
                    {'w': 4, 'text': 'tú', 'lemma': 'tú', 'upos': 'PRON'},
                ],
                'groups': [[1, 2], [3, 4]],
            },
            {
                'position': 2,
                'text': 'Por favor .',
                'words': [
                    {'w': 5, 'text': 'Por', 'lemma': 'por', 'upos': 'ADP'},
                    {'w': 6, 'text': 'favor', 'lemma': 'favor', 'upos': 'NOUN'},
                ],
                'groups': [[5], [6]],
            },
        ],
        'known': [
            {'lemma': 'intentar', 'upos': 'VERB', 'senses': [{'sense': 88, 'glosses': ['try']}]}
        ],
    }


def test_the_request_leaves_out_context_when_there_is_none() -> None:
    req = build_gloss_request(
        language_name='Spanish', level='B1', gloss_language='English',
        sentences=[SentenceToGloss(SECOND, group_words(SECOND))], known=[],
    )  # fmt: skip
    assert 'context' not in json.loads(req.content)
    assert 'Spanish' in req.system and 'B1' in req.system and 'English' in req.system


def new(*glosses: str) -> NewSense:
    return NewSense(glosses=list(glosses))


def good() -> GlossAnswer:
    return GlossAnswer(
        sentences=[
            GlossSentence(
                position=1,
                translation="Don't try to take it out yourself.",
                words=[
                    GlossWord(w=1, gloss='not', new_sense=new('not')),
                    GlossWord(w=2, gloss='you try', sense=88),
                    GlossWord(w=3, gloss='take it out', new_sense=new('take out')),
                    GlossWord(w=4, gloss='you', new_sense=new('you')),
                ],
                groups=[
                    GlossGroup(words=[1, 2], gloss="don't try; try"),
                    GlossGroup(words=[3, 4], gloss='to take it out yourself'),
                ],
            ),
            GlossSentence(
                position=2,
                translation='Please.',
                words=[
                    GlossWord(w=5, gloss='for', new_sense=new('for', 'by')),
                    GlossWord(w=6, gloss='favour', new_sense=new('favour')),
                ],
                groups=[GlossGroup(words=[5, 6], gloss='please')],
            ),
        ]
    )


def test_a_good_answer_with_a_joined_fixed_expression_passes() -> None:
    check_answer(request(), good())


def broken(change: str) -> GlossAnswer:
    answer = good()
    first, second = answer.sentences
    match change:
        case 'missing sentence':
            answer.sentences = [first]
        case 'missing word':
            first.words = first.words[:-1]
        case 'word twice':
            first.words.append(first.words[0])
        case 'split group':
            first.groups = [GlossGroup(words=[1], gloss='not'), GlossGroup(words=[2], gloss='try'),
                            first.groups[1]]  # fmt: skip
        case 'not neighbours':
            second.groups = [GlossGroup(words=[5, 6], gloss='please')]
            first.groups = [GlossGroup(words=[1, 2, 3, 4], gloss='x')]
            first.groups.append(GlossGroup(words=[1, 2], gloss='x'))
        case 'word in no group':
            first.groups = first.groups[:1]
        case 'sense and new_sense':
            first.words[1].new_sense = new('try')
        case 'neither':
            first.words[0].new_sense = None
        case 'invented sense':
            first.words[2].new_sense = None
            first.words[2].sense = 999
        case 'corrected lemma keeps sense':
            first.words[1].lemma = 'tentar'
        case 'empty gloss':
            first.words[0].gloss = '  '
        case 'empty translation':
            first.translation = ''
        case 'too many glosses':
            first.words[0].new_sense = new('a', 'b', 'c', 'd', 'e')
    return answer


@pytest.mark.parametrize(
    ('change', 'message'),
    [
        ('missing sentence', 'every sentence once'),
        ('missing word', 'each of its words once'),
        ('word twice', 'each of its words once'),
        ('split group', 'never split a group'),
        ('not neighbours', 'exactly one group'),
        ('word in no group', 'exactly one group'),
        ('sense and new_sense', 'exactly one of sense and new_sense'),
        ('neither', 'exactly one of sense and new_sense'),
        ('invented sense', 'sense 999 was not offered'),
        ('corrected lemma keeps sense', "not offered for 'tentar'"),
        ('empty gloss', 'gloss is empty'),
        ('empty translation', 'translation is empty'),
        ('too many glosses', '1 to 4'),
    ],
)
def test_a_broken_rule_is_rejected_with_a_clear_message(change: str, message: str) -> None:
    with pytest.raises(GlossRuleError, match=message):
        check_answer(request(), broken(change))


def test_only_neighbouring_groups_may_be_joined() -> None:
    # Three one-word groups: joining the first and the third skips the second
    s = parse(
        ('Eso', 'PRON', 'nsubj', 2, 'ese'),
        ('es', 'AUX', 'cop', 2, 'ser'),
        ('serio', 'ADJ', 'ROOT', None),
    )
    req = build_gloss_request(language_name='Spanish', level='B1', gloss_language='English',
                              sentences=[SentenceToGloss(s, group_words(s))], known=[])  # fmt: skip
    words = [GlossWord(w=w, gloss='x', new_sense=new('x')) for w in (1, 2, 3)]
    answer = GlossAnswer(sentences=[GlossSentence(position=1, translation='x', words=words, groups=[
        GlossGroup(words=[1, 3], gloss='x'), GlossGroup(words=[2], gloss='x')])])  # fmt: skip

    with pytest.raises(GlossRuleError, match='only neighbouring groups'):
        check_answer(req, answer)


def test_a_corrected_lemma_may_use_a_sense_offered_for_the_corrected_form() -> None:
    answer = good()
    answer.sentences[0].words[1].lemma = 'intentar'  # the same as the tagger's: not a fix
    check_answer(request(), answer)
    req = request()
    req.known.append(KnownLexeme('sacar', 'VERB', [KnownSense(7, ['take out'])]))
    fixed = good()
    fixed.sentences[0].words[2] = GlossWord(w=3, gloss='take it out', sense=7, lemma='sacar')
    check_answer(req, fixed)


def test_glosses_are_nfc() -> None:
    word = GlossWord(w=1, gloss='cafe\u0301', new_sense=new('cafe\u0301'))
    assert word.gloss == 'café'
    assert word.new_sense is not None and word.new_sense.glosses == ['café']


@pytest.mark.parametrize('model', [GlossAnswer, TagAnswer])
def test_the_answer_models_convert_to_openai_strict_schemas(model: type) -> None:
    schema = to_strict_json_schema(model)
    assert schema['additionalProperties'] is False
