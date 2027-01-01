"""LOCAL-0701. The spaCy tests use the real es_core_news_md, pinned in pyproject.toml, and
assert only what that model gets right."""

import pytest

from app.gloss.taggers.llm_fallback import LLMTagger, TagAnswer, TagSentence, TagToken
from app.gloss.taggers.spacy_es import spanish_tagger
from app.gloss.tagging import TagError, tagger_for
from tests.fakes import FakeLLM

REPLY = '¡Qué bonito! ¿Cuándo los vas a ver?'


async def test_spacy_splits_sentences_as_exact_slices_of_the_message() -> None:
    sentences = await spanish_tagger().tag(REPLY)

    assert [s.text for s in sentences] == ['¡Qué bonito!', '¿Cuándo los vas a ver?']
    assert all(s.parsed for s in sentences)
    for sentence in sentences:
        assert sentence.text in REPLY
        for token in sentence.tokens:
            assert sentence.text[token.start : token.end] == token.text


async def test_spacy_gives_base_forms_and_a_parse() -> None:
    _, question = await spanish_tagger().tag(REPLY)
    words = {t.text: t for t in question.tokens}

    assert words['vas'].lemma == 'ir'
    assert words['los'].head is not None
    assert words['los'].feats['Case'] == 'Acc'
    assert [t.i for t in question.tokens] == list(range(len(question.tokens)))


async def test_spacy_drops_the_whitespace_around_a_sentence() -> None:
    (sentence,) = await spanish_tagger().tag('  Hola amigo.  ')

    assert sentence.text == 'Hola amigo.'
    assert sentence.tokens[0].start == 0


def test_spanish_gets_spacy_and_other_languages_the_model() -> None:
    llm = FakeLLM()

    assert tagger_for('es', 'Spanish', llm, 'claude-haiku-5-5').found_by == 'tagger'
    assert tagger_for('ja', 'Japanese', llm, 'claude-haiku-5-5').found_by == 'claude'


def token(text: str, lemma: str, upos: str, *feats: str) -> TagToken:
    return TagToken(text=text, lemma=lemma, upos=upos, feats=list(feats))  # type: ignore[arg-type]


JAPANESE = TagAnswer(
    sentences=[
        TagSentence(
            text='𠮷野家で食べた。',
            tokens=[
                token('𠮷野家', '𠮷野家', 'PROPN'),
                token('で', 'で', 'ADP'),
                token('食べ', '食べる', 'VERB', 'VerbForm=Fin'),
                token('た', 'た', 'AUX', 'Tense=Past'),
                token('。', '。', 'PUNCT'),
            ],
        )
    ]
)


async def test_the_model_fallback_finds_positions_in_the_text() -> None:
    llm = FakeLLM()
    llm.answer(JAPANESE)
    tagger = LLMTagger(llm, model='claude-haiku-5-5', language_name='Japanese')

    (sentence,) = await tagger.tag('𠮷野家で食べた。')

    assert sentence.parsed is False
    first = sentence.tokens[0]
    assert (first.start, first.end) == (0, 3)
    assert sentence.tokens[2].feats == {'VerbForm': 'Fin'}
    assert all(t.head is None and t.dep is None for t in sentence.tokens)
    assert llm.calls[0]['model'] == 'claude-haiku-5-5'
    assert 'Japanese' in llm.calls[0]['system']


async def test_the_model_fallback_refuses_a_token_not_in_the_text() -> None:
    llm = FakeLLM()
    answer = JAPANESE.model_copy(deep=True)
    answer.sentences[0].tokens[1] = token('に', 'に', 'ADP')
    llm.answer(answer)
    tagger = LLMTagger(llm, model='claude-haiku-5-5', language_name='Japanese')

    with pytest.raises(TagError, match='Token not in its sentence'):
        await tagger.tag('𠮷野家で食べた。')


async def test_the_model_fallback_refuses_a_sentence_not_in_the_text() -> None:
    llm = FakeLLM()
    llm.answer(JAPANESE)
    tagger = LLMTagger(llm, model='claude-haiku-5-5', language_name='Japanese')

    with pytest.raises(TagError, match='Sentence not in the text'):
        await tagger.tag('吉野家で食べた。')


async def test_the_model_fallback_refuses_a_feature_without_one_equals() -> None:
    llm = FakeLLM()
    answer = JAPANESE.model_copy(deep=True)
    answer.sentences[0].tokens[3] = token('た', 'た', 'AUX', 'TensePast')
    llm.answer(answer)
    tagger = LLMTagger(llm, model='claude-haiku-5-5', language_name='Japanese')

    with pytest.raises(TagError, match='Name=Value'):
        await tagger.tag('𠮷野家で食べた。')


async def test_spacy_keeps_only_the_verb_in_the_base_form_of_a_verb_with_a_pronoun() -> None:
    (sentence,) = await spanish_tagger().tag('No intentes sacarlo tú.')

    assert {t.text: t.lemma for t in sentence.tokens}['sacarlo'] == 'sacar'
