"""Logs each word looked up in a gloss bubble (S1-03, LOCAL-0804). Insert-only."""

from typing import Any

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.auth import CurrentUser, Session
from app.models import Sentence, UserLanguage, WordLookup
from app.schemas.word_lookups import WordLookupIn

router = APIRouter(prefix='/word-lookups', tags=['word-lookups'])


def lexemes_of(segment: dict[str, Any]) -> set[int]:
    """The lexemes a lookup may name: the idiom's own, and each of its words'."""
    found = {word['lexeme'] for word in segment['words'] if 'lexeme' in word}
    if 'lexeme' in segment:
        found.add(segment['lexeme'])
    return found


@router.post('', status_code=status.HTTP_204_NO_CONTENT)
async def log_word_lookup(body: WordLookupIn, user: CurrentUser, session: Session) -> Response:
    # Only my own chat sentences. Shared sentences (news, decks) have no user_language_id
    # until S4 decides how their lookups are attributed, so they answer 404 too.
    sentence = await session.scalar(
        select(Sentence)
        .join(UserLanguage, UserLanguage.id == Sentence.user_language_id)
        .where(Sentence.id == body.sentence_id, UserLanguage.user_id == user.id)
    )
    if sentence is None or sentence.user_language_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Sentence not found')

    segment = next((s for s in sentence.segments if s['id'] == body.segment), None)
    if segment is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, 'No such segment')
    if body.lexeme_id not in lexemes_of(segment):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, 'No such word in that segment')

    session.add(
        WordLookup(
            user_language_id=sentence.user_language_id,
            sentence_id=sentence.id,
            segment=body.segment,
            lexeme_id=body.lexeme_id,
        )
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
