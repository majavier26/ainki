"""LOCAL-0703: looking words up before the call, matching the answer after it."""

import logging

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.gloss.checks import check_answer
from app.gloss.dictionary import Lookup, Match, build_sentences, look_up, match_words
from app.gloss.grouping import group_words
from app.gloss.tagging import TaggedSentence
from app.models import GrammarValue, Lexeme, LexemeSense, SenseGloss
from app.prompts.gloss import (
    GlossAnswer,
    GlossGroup,
    GlossRequest,
    GlossSentence,
    GlossWord,
    NewSense,
    SentenceToGloss,
    build_gloss_request,
)
from tests.factories import make_lexeme, make_sense
from tests.test_grouping import parse


async def prepare(
    session: AsyncSession, *sentences: TaggedSentence, language: str = 'es'
) -> tuple[Lookup, GlossRequest]:
    to_gloss = [SentenceToGloss(s, group_words(s)) for s in sentences]
    lookup = await look_up(session, language_code=language, gloss_language='en', sentences=to_gloss)
    request = build_gloss_request(
        language_name='Spanish',
        level='B1',
        gloss_language='English',
        sentences=to_gloss,
        known=lookup.known,
    )
    return lookup, request


async def match(
    session: AsyncSession,
    lookup: Lookup,
    request: GlossRequest,
    answer: GlossAnswer,
    language: str = 'es',
) -> dict[int, Match]:
    check_answer(request, answer)
    return await match_words(
        session,
        language_code=language,
        gloss_language='en',
        found_by='tagger',
        model='claude-test',
        prompt_version='gloss-v1',
        request=request,
        answer=answer,
        lookup=lookup,
    )


def one_sentence(
    words: list[GlossWord], groups: list[list[int]], translation: str = 'x'
) -> GlossAnswer:
    return GlossAnswer(
        sentences=[
            GlossSentence(
                position=1,
                translation=translation,
                words=words,
                groups=[GlossGroup(words=g, gloss='group') for g in groups],
            )
        ]
    )


def new(*glosses: str) -> NewSense:
    return NewSense(glosses=list(glosses))


async def count(session: AsyncSession, model: type) -> int:
    return await session.scalar(select(func.count()).select_from(model)) or 0


async def gloss(session: AsyncSession, sense: LexemeSense, *terms: str) -> None:
    session.add_all(
        SenseGloss(sense_id=sense.id, gloss_language='en', position=n, term=t)
        for n, t in enumerate(terms, start=1)
    )
    await session.flush()


async def test_a_known_word_and_its_offered_sense_are_reused(session: AsyncSession) -> None:
    intentar = await make_lexeme(session, lemma='intentar', upos='VERB')
    sense = await make_sense(session, intentar)
    await gloss(session, sense, 'try', 'attempt')
    lookup, request = await prepare(session, parse(('intentes', 'VERB', 'ROOT', None, 'intentar')))
    assert [(k.lemma, [(s.sense, s.glosses) for s in k.senses]) for k in request.known] == [
        ('intentar', [(sense.id, ['try', 'attempt'])])
    ]
    before = (await count(session, Lexeme), await count(session, LexemeSense))

    matches = await match(
        session,
        lookup,
        request,
        one_sentence([GlossWord(w=1, gloss='you try', sense=sense.id)], [[1]]),
    )

    assert matches[1].lexeme == intentar.id and matches[1].sense == sense.id
    assert (await count(session, Lexeme), await count(session, LexemeSense)) == before


async def test_an_unknown_word_creates_a_lexeme_a_sense_and_its_glosses(
    session: AsyncSession,
) -> None:
    lookup, request = await prepare(session, parse(('acompañe', 'VERB', 'ROOT', None, 'acompañar')))
    assert request.known == []

    matches = await match(
        session,
        lookup,
        request,
        one_sentence(
            [GlossWord(w=1, gloss='accompany', new_sense=new('accompany', 'go with', 'Accompany'))],
            [[1]],
        ),
    )

    lexeme = await session.get(Lexeme, matches[1].lexeme)
    assert lexeme is not None
    assert (lexeme.lemma, lexeme.upos, lexeme.found_by, lexeme.noun_class_id) == (
        'acompañar',
        'VERB',
        'tagger',
        None,
    )
    sense = await session.get(LexemeSense, matches[1].sense)
    assert sense is not None
    assert (sense.sense_order, sense.model, sense.prompt_version) == (1, 'claude-test', 'gloss-v1')
    terms = await session.scalars(
        select(SenseGloss.term).where(SenseGloss.sense_id == sense.id).order_by(SenseGloss.position)
    )
    assert list(terms) == ['accompany', 'go with']


async def test_a_new_sense_of_a_known_word_gets_the_next_order(session: AsyncSession) -> None:
    sacar = await make_lexeme(session, lemma='sacar', upos='VERB')
    await make_sense(session, sacar, sense_order=1)
    lookup, request = await prepare(session, parse(('sacarlo', 'VERB', 'ROOT', None, 'sacar')))

    matches = await match(
        session,
        lookup,
        request,
        one_sentence([GlossWord(w=1, gloss='take out', new_sense=new('take out'))], [[1]]),
    )

    assert matches[1].lexeme == sacar.id
    sense = await session.get(LexemeSense, matches[1].sense)
    assert sense is not None and sense.sense_order == 2


async def test_a_word_tagged_aux_finds_the_verb_lexeme(session: AsyncSession) -> None:
    ser = await make_lexeme(session, lemma='ser', upos='VERB')
    sense = await make_sense(session, ser)
    lookup, request = await prepare(session, parse(('es', 'AUX', 'cop', None, 'ser')))
    assert [k.lemma for k in request.known] == ['ser']

    matches = await match(
        session, lookup, request, one_sentence([GlossWord(w=1, gloss='is', sense=sense.id)], [[1]])
    )

    assert matches[1].lexeme == ser.id


async def test_a_masculine_noun_matches_the_masculine_lexeme(session: AsyncSession) -> None:
    masc = await session.scalar(
        select(GrammarValue.id).where(
            GrammarValue.language_code == 'es',
            GrammarValue.feature == 'Gender',
            GrammarValue.ud_value == 'Masc',
        )
    )
    classless = await make_lexeme(session, lemma='andén', upos='NOUN')
    masculine = await make_lexeme(session, lemma='andén', upos='NOUN', noun_class_id=masc)
    sense = await make_sense(session, masculine)
    await make_sense(session, classless)
    lookup, request = await prepare(
        session, parse(('andén', 'NOUN', 'ROOT', None, 'andén', 'Gender=Masc|Number=Sing'))
    )
    assert lookup.lexemes == {('andén', 'NOUN', masc): masculine.id}

    matches = await match(
        session,
        lookup,
        request,
        one_sentence([GlossWord(w=1, gloss='platform', sense=sense.id)], [[1]]),
    )

    assert matches[1].lexeme == masculine.id
    # A new andén sense would go to the masculine lexeme too
    assert lookup.key(request.words[1].token) == ('andén', 'NOUN', masc)


async def test_a_corrected_lemma_gets_its_own_lexeme_and_is_logged(
    session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    lookup, request = await prepare(session, parse(('Dime', 'VERB', 'ROOT', None, 'dimir')))

    with caplog.at_level(logging.INFO, logger='app.gloss.dictionary'):
        matches = await match(
            session,
            lookup,
            request,
            one_sentence(
                [GlossWord(w=1, gloss='tell me', new_sense=new('tell', 'say'), lemma='decir')],
                [[1]],
            ),
        )

    lexeme = await session.get(Lexeme, matches[1].lexeme)
    assert lexeme is not None and lexeme.lemma == 'decir'
    (record,) = [r for r in caplog.records if getattr(r, 'event', None) == 'lemma_fix']
    assert (record.tagger_lemma, record.model_lemma, record.language) == ('dimir', 'decir', 'es')  # type: ignore[attr-defined]


async def test_the_same_new_word_twice_makes_one_meaning(session: AsyncSession) -> None:
    lookup, request = await prepare(
        session,
        parse(
            ('Corre', 'VERB', 'ROOT', None, 'correr'),
            (',', 'PUNCT', 'punct', 0),
            ('corre', 'VERB', 'conj', 0, 'correr'),
        ),
    )
    before = await count(session, LexemeSense)

    matches = await match(
        session,
        lookup,
        request,
        one_sentence(
            [
                GlossWord(w=1, gloss='run', new_sense=new('run')),
                GlossWord(w=2, gloss='run', new_sense=new('run')),
            ],
            [[1], [2]],
        ),
    )

    assert matches[1] == matches[2]
    assert await count(session, LexemeSense) == before + 1


async def test_an_astral_sentence_builds_a_glossed_sentence_that_passes_the_contract(
    session: AsyncSession,
) -> None:
    # 𠮷野家で食べた。 from the model fallback: no parse, one word per group
    tagged = parse(
        ('𠮷野家', 'PROPN', None, None),
        ('で', 'ADP', None, None),
        ('食べた', 'VERB', None, None, '食べる'),
        ('。', 'PUNCT', None, None),
        parsed=False,
    )
    tagged = TaggedSentence('𠮷野家 で 食べた 。', tagged.tokens, False)
    lookup, request = await prepare(session, tagged, language='ja')
    answer = one_sentence(
        [
            GlossWord(w=1, gloss='Yoshinoya', new_sense=new('Yoshinoya')),
            GlossWord(w=2, gloss='at', new_sense=new('at')),
            GlossWord(w=3, gloss='ate', new_sense=new('eat')),
        ],
        [[1], [2], [3]],
        translation='I ate at Yoshinoya.',
    )
    matches = await match(session, lookup, request, answer, language='ja')

    (sentence,) = build_sentences(request, answer, matches, lookup)

    assert sentence.translation == 'I ate at Yoshinoya.'
    assert [s.id for s in sentence.segments] == ['s1', 's2', 's3']
    first, second, _ = (s.words[0] for s in sentence.segments)
    assert (first.start, first.end) == (0, 4)  # 𠮷 is two UTF-16 units
    assert (second.start, second.end) == (5, 6)
    assert first.lexeme == matches[1].lexeme and first.sense == matches[1].sense


async def test_segments_follow_the_answer_groups_with_a_joined_expression(
    session: AsyncSession,
) -> None:
    lookup, request = await prepare(
        session,
        parse(
            ('Por', 'ADP', 'advmod', None, 'por'),
            ('favor', 'NOUN', 'fixed', 0, 'favor'),
            ('.', 'PUNCT', 'punct', 0),
        ),
    )
    answer = GlossAnswer(
        sentences=[
            GlossSentence(
                position=1,
                translation='Please.',
                words=[
                    GlossWord(w=1, gloss='for', new_sense=new('for')),
                    GlossWord(w=2, gloss='favour', new_sense=new('favour')),
                ],
                groups=[GlossGroup(words=[1, 2], gloss='please')],
            )
        ]
    )
    matches = await match(session, lookup, request, answer)

    (sentence,) = build_sentences(request, answer, matches, lookup)

    (segment,) = sentence.segments
    assert segment.gloss == 'please' and segment.lexeme is None
    assert [w.gloss for w in segment.words] == ['for', 'favour']
    assert segment.model_dump(exclude_none=True)['words'][0].keys() >= {
        'start',
        'end',
        'gloss',
        'lexeme',
    }
