"""Which cards are up for review now (S2-01, LOCAL-1102).

Due cards first, oldest due_at first; then new cards, up to NEW_CARDS_PER_DAY a local day. Only
cards of live notes in one user language count. A new produce card waits until its note's
recognize card has graduated to review, so a new word's two cards don't come up back to back.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import ColumnElement, Select, case, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models import Card, Note, ReviewLog
from app.models.enums import CardDirection, CardState

NEW_CARDS_PER_DAY = 15


def local_midnight(now: datetime, timezone: str) -> datetime:
    """The start of today in the learner's time zone, in UTC. UTC if the zone won't load."""
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo('UTC')
    local = now.astimezone(zone)
    return datetime.combine(local.date(), time(), tzinfo=zone).astimezone(UTC)


def _live(user_language_id: uuid.UUID) -> list[ColumnElement[bool]]:
    return [Note.user_language_id == user_language_id, Note.deleted_at.is_(None)]


def _due(user_language_id: uuid.UUID, now: datetime) -> Select[tuple[Card, Note]]:
    return (
        select(Card, Note)
        .join(Note, Note.id == Card.note_id)
        .where(*_live(user_language_id), Card.state != CardState.new, Card.due_at <= now)
        .order_by(Card.due_at, Card.id)
    )


def _new(user_language_id: uuid.UUID) -> Select[tuple[Card, Note]]:
    recognize = aliased(Card)
    graduated = exists().where(
        recognize.note_id == Card.note_id,
        recognize.direction == CardDirection.recognize,
        recognize.state == CardState.review,
    )
    return (
        select(Card, Note)
        .join(Note, Note.id == Card.note_id)
        .where(
            *_live(user_language_id),
            Card.state == CardState.new,
            (Card.direction == CardDirection.recognize) | graduated,
        )
        .order_by(
            Note.created_at,
            case((Card.direction == CardDirection.recognize, 0), else_=1),
            Card.id,
        )
    )


async def new_left_today(
    session: AsyncSession, user_language_id: uuid.UUID, now: datetime, timezone: str
) -> int:
    """NEW_CARDS_PER_DAY less the distinct cards first answered since local midnight."""
    started = await session.scalar(
        select(func.count(func.distinct(ReviewLog.card_id)))
        .join(Card, Card.id == ReviewLog.card_id)
        .join(Note, Note.id == Card.note_id)
        .where(
            Note.user_language_id == user_language_id,
            ReviewLog.state_before == CardState.new,
            ReviewLog.reviewed_at >= local_midnight(now, timezone),
        )
    )
    return max(0, NEW_CARDS_PER_DAY - (started or 0))


@dataclass(frozen=True)
class Summary:
    due: int
    new: int
    next_due_at: datetime | None

    @property
    def total(self) -> int:
        return self.due + self.new


async def summary(
    session: AsyncSession, user_language_id: uuid.UUID, now: datetime, timezone: str
) -> Summary:
    due = await session.scalar(
        select(func.count()).select_from(_due(user_language_id, now).order_by(None).subquery())
    )
    waiting = await session.scalar(
        select(func.count()).select_from(_new(user_language_id).order_by(None).subquery())
    )
    left = await new_left_today(session, user_language_id, now, timezone)
    next_due_at = await session.scalar(
        select(func.min(Card.due_at))
        .join(Note, Note.id == Card.note_id)
        .where(*_live(user_language_id), Card.state != CardState.new, Card.due_at > now)
    )
    return Summary(due=due or 0, new=min(left, waiting or 0), next_due_at=next_due_at)


async def queue(
    session: AsyncSession, user_language_id: uuid.UUID, now: datetime, timezone: str, limit: int
) -> tuple[list[tuple[Card, Note]], Summary]:
    """The due cards in order, then the new cards offered today, cut at limit."""
    counts = await summary(session, user_language_id, now, timezone)
    due = [
        (card, note)
        for card, note in await session.execute(_due(user_language_id, now).limit(limit))
    ]
    room = min(limit - len(due), counts.new)
    new = (
        [(card, note) for card, note in await session.execute(_new(user_language_id).limit(room))]
        if room > 0
        else []
    )
    return due + new, counts
