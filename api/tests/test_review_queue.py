"""LOCAL-1102: the review queue, the summary and the daily new-card limit."""

from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Card, Note, User, UserLanguage
from app.models.enums import CardDirection, CardState
from tests.conftest import OTHER_ALLOWED_EMAIL, Clock
from tests.factories import cards_of, make_note, make_review_log, make_user, make_user_language
from tests.test_conversations import signed_in_with, user_language

NOW = datetime(2027, 1, 2, 16, 30, tzinfo=UTC)  # 00:30 on the 3rd in Manila


async def mine(client: AsyncClient, session: AsyncSession, clock: Clock) -> UserLanguage:
    clock.now = NOW
    (spanish,) = await signed_in_with(client, 'es')  # timezone Asia/Manila
    return await user_language(session, spanish)


async def note_at(
    session: AsyncSession, language: UserLanguage, created: datetime, front: str = 'el andén'
) -> Note:
    note = await make_note(session, language, front=front)
    await session.execute(update(Note).where(Note.id == note.id).values(created_at=created))
    return note


async def schedule(session: AsyncSession, card: Card, **values: Any) -> None:
    await session.execute(update(Card).where(Card.id == card.id).values(**values))


async def review_card(session: AsyncSession, card: Card, due_at: datetime) -> None:
    await schedule(
        session,
        card,
        state=CardState.review,
        stability=5.0,
        difficulty=5.0,
        due_at=due_at,
        last_review_at=due_at - timedelta(days=5),
    )


async def get_queue(client: AsyncClient, **params: Any) -> Any:
    res = await client.get('/api/review/queue', params=params)
    assert res.status_code == 200, res.text
    return res.json()


def card_ids(queue: Any) -> list[str]:
    return [item['card_id'] for item in queue['items']]


async def test_due_cards_come_first_oldest_first_then_new_ones(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    older = await cards_of(session, await note_at(session, spanish, NOW - timedelta(days=9), 'a'))
    newer = await cards_of(session, await note_at(session, spanish, NOW - timedelta(days=8), 'b'))
    fresh = await cards_of(session, await note_at(session, spanish, NOW - timedelta(days=1), 'c'))
    await review_card(session, newer[CardDirection.recognize], NOW - timedelta(hours=5))
    await review_card(session, older[CardDirection.recognize], NOW - timedelta(hours=1))
    # A learning card due in 5 minutes isn't due yet
    await schedule(
        session,
        older[CardDirection.produce],
        state=CardState.learning,
        step=1,
        stability=2.0,
        difficulty=5.0,
        due_at=NOW + timedelta(minutes=5),
        last_review_at=NOW,
    )

    queue = await get_queue(client)

    # Then the new cards, oldest note first: newer's produce card is offered because its
    # recognize card has graduated; older's produce card is learning, so not new
    assert card_ids(queue) == [
        str(newer[CardDirection.recognize].id),
        str(older[CardDirection.recognize].id),
        str(newer[CardDirection.produce].id),
        str(fresh[CardDirection.recognize].id),
    ]
    assert (queue['due'], queue['new']) == (2, 2)
    first = queue['items'][0]
    assert first['note'] == {'front': 'b', 'back': 'platform'}
    assert first['state'] == 'review'


async def test_a_new_produce_card_waits_for_its_recognize_card_to_graduate(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    waiting = await cards_of(session, await note_at(session, spanish, NOW - timedelta(days=2), 'a'))
    ready = await cards_of(session, await note_at(session, spanish, NOW - timedelta(days=1), 'b'))
    await review_card(session, ready[CardDirection.recognize], NOW + timedelta(days=3))

    queue = await get_queue(client)

    assert card_ids(queue) == [
        str(waiting[CardDirection.recognize].id),
        str(ready[CardDirection.produce].id),
    ]


async def test_cards_of_deleted_notes_other_languages_and_other_users_are_left_out(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    deleted = await note_at(session, spanish, NOW - timedelta(days=1))
    await session.execute(update(Note).where(Note.id == deleted.id).values(deleted_at=NOW))
    me = await session.get(User, spanish.user_id)
    assert me is not None
    turkish = await make_user_language(session, me, language_code='tr', is_current=False)
    await note_at(session, turkish, NOW - timedelta(days=1))
    stranger = await make_user(session, email=OTHER_ALLOWED_EMAIL)
    await note_at(session, await make_user_language(session, stranger), NOW - timedelta(days=1))

    queue = await get_queue(client)

    assert queue == {'items': [], 'due': 0, 'new': 0}


async def new_notes(session: AsyncSession, language: UserLanguage, count: int) -> list[Note]:
    return [
        await note_at(session, language, NOW - timedelta(hours=count - i), f'word {i}')
        for i in range(count)
    ]


async def test_fifteen_new_cards_a_day(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    await new_notes(session, spanish, 20)

    assert (await get_queue(client))['new'] == 15


async def test_cards_started_today_count_against_the_limit_once_each(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    notes = await new_notes(session, spanish, 20)
    started = [(await cards_of(session, note))[CardDirection.recognize] for note in notes[:5]]
    for card in started:
        await make_review_log(session, card, reviewed_at=NOW - timedelta(minutes=10))
        # Started cards are learning now, so they aren't new any more
        await schedule(
            session,
            card,
            state=CardState.learning,
            step=1,
            stability=2.0,
            difficulty=5.0,
            due_at=NOW + timedelta(minutes=5),
            last_review_at=NOW - timedelta(minutes=10),
        )
    await make_review_log(
        session,
        started[0],
        reviewed_at=NOW - timedelta(minutes=5),
    )

    assert (await get_queue(client))['new'] == 10


async def test_the_day_starts_at_local_midnight(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    notes = await new_notes(session, spanish, 20)
    card = (await cards_of(session, notes[0]))[CardDirection.recognize]
    # 23:50 in Manila on the 2nd: yesterday, locally, though it's the same UTC date as NOW
    await make_review_log(session, card, reviewed_at=datetime(2027, 1, 2, 15, 50, tzinfo=UTC))

    assert (await get_queue(client))['new'] == 15


async def test_limit_cuts_the_items_but_not_the_counts(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    await new_notes(session, spanish, 5)

    queue = await get_queue(client, limit=3)

    assert len(queue['items']) == 3
    assert queue['new'] == 5
    assert (await client.get('/api/review/queue', params={'limit': 0})).status_code == 422
    assert (await client.get('/api/review/queue', params={'limit': 201})).status_code == 422


async def test_the_summary_matches_the_queue(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    spanish = await mine(client, session, clock)
    notes = await new_notes(session, spanish, 3)
    later = (await cards_of(session, notes[0]))[CardDirection.recognize]
    await review_card(session, later, NOW + timedelta(hours=3))
    due = (await cards_of(session, notes[1]))[CardDirection.recognize]
    await review_card(session, due, NOW - timedelta(hours=1))

    summary = (await client.get('/api/review/summary')).json()
    queue = await get_queue(client)

    # New: both graduated notes' produce cards, and notes[2]'s recognize card
    assert summary == {
        'due': 1,
        'new': 3,
        'total': 4,
        'next_due_at': '2027-01-02T19:30:00Z',
    }
    assert len(queue['items']) == summary['total']


async def test_the_summary_leaves_out_next_due_at_when_nothing_is_scheduled(
    client: AsyncClient, session: AsyncSession, clock: Clock
) -> None:
    await mine(client, session, clock)

    assert (await client.get('/api/review/summary')).json() == {'due': 0, 'new': 0, 'total': 0}


async def test_no_current_language_answers_409(client: AsyncClient) -> None:
    await signed_in_with(client)

    assert (await client.get('/api/review/summary')).status_code == 409
    assert (await client.get('/api/review/queue')).status_code == 409
