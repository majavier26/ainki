"""Form evidence from corrections (S1-04, LOCAL-0904). form_skills arrive in S2-04; until then
each verb form a correction changed is logged, one line per item, in a shape S2-04 can read."""

import json
import logging
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FormPattern

logger = logging.getLogger(__name__)

VERB_UPOS = frozenset({'VERB', 'AUX'})


@dataclass(frozen=True)
class FormEvidence:
    """One corrected verb: what I wrote, what was needed, and the needed form's features."""

    lemma: str
    upos: str
    wrote: str
    needed: str
    feats: Mapping[str, str]


def joined_feats(feats: Mapping[str, str]) -> str:
    """UD style, sorted by name: Mood=Sub|Tense=Imp"""
    return '|'.join(f'{name}={feats[name]}' for name in sorted(feats))


def matching_pattern(feats: Mapping[str, str], patterns: Sequence[FormPattern]) -> int | None:
    """The one pattern whose feats are all in feats, or None when none or several are."""
    found = [p.id for p in patterns if all(feats.get(k) == v for k, v in p.feats.items())]
    return found[0] if len(found) == 1 else None


async def log_form_evidence(
    session: AsyncSession,
    *,
    user_language_id: uuid.UUID,
    message_id: uuid.UUID,
    language_code: str,
    evidence: Sequence[FormEvidence],
) -> None:
    verbs = [e for e in evidence if e.upos in VERB_UPOS]
    if not verbs:
        return
    patterns = (
        await session.scalars(select(FormPattern).where(FormPattern.language_code == language_code))
    ).all()
    for item in verbs:
        fields = {
            'event': 'form_evidence',
            'reason': 'correction',
            'user_language_id': str(user_language_id),
            'message_id': str(message_id),
            'lemma': item.lemma,
            'wrote': item.wrote,
            'needed': item.needed,
            'feats': joined_feats(item.feats),
            'form_pattern_id': matching_pattern(item.feats, patterns),
        }
        logger.info('form_evidence %s', json.dumps(fields, ensure_ascii=False), extra=fields)
