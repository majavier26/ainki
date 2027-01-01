"""Saves a word from a chat as a note with two cards (S1-05, LOCAL-1002)."""

import unicodedata

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.auth import CurrentUser, Session
from app.models import (
    Card,
    GrammarValue,
    Lexeme,
    LexemeSense,
    Note,
    SenseGloss,
    Sentence,
    UserLanguage,
)
from app.models.cards import WORD_NOTE
from app.models.enums import CardDirection, NoteSource
from app.routers.word_lookups import lexemes_of
from app.schemas.notes import CreateWordNote, NoteOut

router = APIRouter(prefix='/notes', tags=['notes'])

NO_GLOSS = 'That meaning has no gloss in your language'


@router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=NoteOut,
    response_model_exclude_none=True,
    responses={200: {'model': NoteOut, 'description': 'Already saved: the note that exists'}},
)
async def create_word_note(
    body: CreateWordNote, user: CurrentUser, session: Session, response: Response
) -> NoteOut:
    # Only my own sentences; someone else's answers 404, so ids can't be probed
    sentence = await session.scalar(
        select(Sentence)
        .join(UserLanguage, UserLanguage.id == Sentence.user_language_id)
        .where(Sentence.id == body.sentence_id, UserLanguage.user_id == user.id)
    )
    if sentence is None or sentence.user_language_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Sentence not found')
    # Sprint 1 saves from chat only: news and deck sentences come later
    if sentence.message_id is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, 'Not a chat sentence')
    if not any(body.lexeme_id in lexemes_of(segment) for segment in sentence.segments):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, 'No such word in that sentence')

    found = (
        await session.execute(
            select(Lexeme.lemma, Lexeme.reading, GrammarValue.hint)
            .join(LexemeSense, LexemeSense.lexeme_id == Lexeme.id)
            .outerjoin(GrammarValue, GrammarValue.id == Lexeme.noun_class_id)
            .where(LexemeSense.id == body.sense_id, Lexeme.id == body.lexeme_id)
        )
    ).first()
    if found is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, 'No such meaning of that word')
    lemma, reading, hint = found
    glosses = list(
        await session.scalars(
            select(SenseGloss.term)
            .where(
                SenseGloss.sense_id == body.sense_id,
                SenseGloss.gloss_language == user.gloss_language,
            )
            .order_by(SenseGloss.position)
        )
    )
    if not glosses:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, NO_GLOSS)

    # el andén. A feminine noun with a stressed a (el agua) is wrong until S2-03's editing
    front = unicodedata.normalize('NFC', f'{hint} {lemma}' if hint else lemma)
    back = ', '.join(glosses)
    # A double tap can't save twice: the partial unique index decides, in the database
    note_id = await session.scalar(
        insert(Note)
        .values(
            user_language_id=sentence.user_language_id,
            lexeme_id=body.lexeme_id,
            sense_id=body.sense_id,
            example_sentence_id=sentence.id,
            front=front,
            back=back,
            reading=reading,
            source=NoteSource.chat,
            source_message_id=sentence.message_id,
        )
        .on_conflict_do_nothing(
            index_elements=['user_language_id', 'lexeme_id', 'sense_id'],
            index_where=text(WORD_NOTE),
        )
        .returning(Note.id)
    )
    if note_id is not None:
        session.add_all(
            Card(note_id=note_id, direction=direction)
            for direction in (CardDirection.recognize, CardDirection.produce)
        )
        await session.commit()
        return NoteOut(id=note_id, front=front, back=back, reading=reading)

    existing = await session.scalar(
        select(Note).where(
            Note.user_language_id == sentence.user_language_id,
            Note.lexeme_id == body.lexeme_id,
            Note.sense_id == body.sense_id,
            Note.deleted_at.is_(None),
        )
    )
    assert existing is not None
    response.status_code = status.HTTP_200_OK
    return NoteOut(
        id=existing.id, front=existing.front, back=existing.back, reading=existing.reading
    )
