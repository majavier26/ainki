import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Lexeme, LexemePart, LexemeSense, SenseGloss
from app.models.enums import LexemeKind
from tests.factories import make_lexeme, make_sense


async def test_second_word_with_no_noun_class_is_rejected(session: AsyncSession) -> None:
    await make_lexeme(session, lemma='andén', upos='NOUN', noun_class_id=None)

    with pytest.raises(IntegrityError, match='uq_lexemes_language_code_lemma_upos_noun_class_id'):
        await make_lexeme(session, lemma='andén', upos='NOUN', noun_class_id=None)


async def test_same_gloss_in_different_case_is_rejected(session: AsyncSession) -> None:
    sense = await make_sense(session, await make_lexeme(session, lemma='acaparar', upos='VERB'))
    session.add(SenseGloss(sense_id=sense.id, gloss_language='en', position=0, term='Hoard'))
    await session.flush()

    session.add(SenseGloss(sense_id=sense.id, gloss_language='en', position=1, term='hoard'))
    with pytest.raises(IntegrityError, match='ix_sense_glosses_sense_id_gloss_language_lower_term'):
        await session.flush()


@pytest.mark.parametrize('with_lexeme, slot', [(True, 'a person'), (False, None)])
async def test_part_needs_exactly_one_of_lexeme_or_slot(
    session: AsyncSession, with_lexeme: bool, slot: str | None
) -> None:
    idiom = await make_lexeme(session, lemma='echar de menos', upos='VERB', kind=LexemeKind.idiom)
    word = await make_lexeme(session, lemma='echar', upos='VERB')

    session.add(
        LexemePart(
            idiom_id=idiom.id,
            position=0,
            lexeme_id=word.id if with_lexeme else None,
            slot=slot,
        )
    )
    with pytest.raises(IntegrityError, match='ck_lexeme_parts_lexeme_or_slot'):
        await session.flush()


async def test_unknown_upos_is_rejected(session: AsyncSession) -> None:
    with pytest.raises(IntegrityError, match='ck_lexemes_upos_is_ud'):
        await make_lexeme(session, upos='NOUNISH')


async def test_deleting_a_lexeme_deletes_its_meanings_and_glosses(session: AsyncSession) -> None:
    lexeme = await make_lexeme(session, lemma='acaparar', upos='VERB')
    sense = await make_sense(session, lexeme)
    session.add_all(
        [
            SenseGloss(sense_id=sense.id, gloss_language='en', position=0, term='hoard'),
            SenseGloss(sense_id=sense.id, gloss_language='en', position=1, term='stockpile'),
        ]
    )
    await session.flush()

    await session.execute(delete(Lexeme).where(Lexeme.id == lexeme.id))

    senses = await session.scalar(
        select(func.count()).select_from(LexemeSense).where(LexemeSense.lexeme_id == lexeme.id)
    )
    glosses = await session.scalar(
        select(func.count()).select_from(SenseGloss).where(SenseGloss.sense_id == sense.id)
    )
    assert (senses, glosses) == (0, 0)
