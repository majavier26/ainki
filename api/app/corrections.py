"""The correction job (S1-04, LOCAL-0901): runs beside the reply after a learner message is
saved, in its own session.

number the words → ask the model once → check → build the better text → save. A failure (the
model's error or refusal, a tagging error, a broken rule) is logged at WARNING and saves
nothing: a correction isn't worth a second call. Nothing ever escapes the task."""

import logging
import re
import uuid
from dataclasses import dataclass

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionFactory
from app.form_evidence import FormEvidence, log_form_evidence
from app.gloss.grouping import utf16_offset
from app.gloss.tagging import TagError, Tagger, Token, local_tagger_for
from app.grammar_points import ensure_grammar_point, mistake_type_id
from app.jobs import spawn
from app.llm import LLM, LLMError
from app.models import (
    Conversation,
    Correction,
    CorrectionItem,
    GrammarPoint,
    Language,
    Message,
    User,
    UserLanguage,
)
from app.models.enums import MISTAKE_CODES, CorrectionOp, GrammarPointSource, MessageRole
from app.prompts.correction import (
    CORRECTION_PROMPT_VERSION,
    Change,
    CorrectionAnswer,
    CorrectionRequest,
    MessageWord,
    OfferedRule,
    OfferedTopic,
    build_correction_request,
)
from app.settings import Settings

logger = logging.getLogger(__name__)

MAX_CORRECTION_TOKENS = 2048
# Past this many rules in a language, the prompt sends most topics by name only (LOCAL-0907)
RULE_CUTOFF = 60
# A language without a tagger: words (with inner apostrophes and hyphens) and any other single
# character that isn't a space, so punctuation is numbered too
SIMPLE_TOKEN = re.compile(r"\w+(?:['’-]\w+)*|[^\s]")


class CorrectionRuleError(Exception):
    """The model's answer breaks a rule the server checks. Counts as a failure."""


FAILURES = (LLMError, TagError, CorrectionRuleError, ValidationError)


def start_correction(
    message_id: uuid.UUID, *, llm: LLM, settings: Settings, session_factory: SessionFactory
) -> None:
    """Starts the correction job. Nothing waits for it."""
    spawn(correct_message(message_id, llm=llm, settings=settings, session_factory=session_factory))


# Numbering the words


def split_words(body: str) -> list[MessageWord]:
    return [
        MessageWord(w=n, text=m.group(), start=m.start(), end=m.end(), token=None)
        for n, m in enumerate(SIMPLE_TOKEN.finditer(body), start=1)
    ]


async def number_words(body: str, tagger: Tagger | None) -> list[MessageWord]:
    """The message's words and punctuation marks, numbered from 1 through the whole message:
    the tagger's tokens when the language has a tagger, a simple split otherwise."""
    if tagger is None:
        return split_words(body)
    words: list[MessageWord] = []
    cursor = 0
    for sentence in await tagger.tag(body):
        offset = body.find(sentence.text, cursor)
        if offset < 0:
            raise TagError(f'sentence {sentence.text!r} is not in the message')
        for token in sentence.tokens:
            if not token.text.strip():
                continue  # spaCy's whitespace tokens
            start, end = offset + token.start, offset + token.end
            if body[start:end] != token.text:
                raise TagError(f'token {token.text!r} is not at {start} in the message')
            words.append(MessageWord(len(words) + 1, token.text, start, end, token))
        cursor = offset + len(sentence.text)
    return words


# Checking the answer


def check_answer(request: CorrectionRequest, answer: CorrectionAnswer) -> list[Change]:
    """The answer's changes in text order, with replacements stripped. Raises
    CorrectionRuleError for any broken rule."""
    if answer.natural != (not answer.changes):
        raise CorrectionRuleError('natural must be true exactly when there are no changes')
    n = len(request.words)
    rules = request.rules
    changes: list[Change] = []
    for change in answer.changes:
        replacement = change.replacement.strip()
        if change.operation == 'missing':
            if not 1 <= change.first <= n + 1:
                raise CorrectionRuleError(f'missing before word {change.first}, which is not there')
            last = None
        else:
            last = change.first if change.last is None else change.last
            if not 1 <= change.first <= last <= n:
                raise CorrectionRuleError(f'words {change.first} to {last} are not in the message')
        if change.operation == 'unnecessary':
            if replacement:
                raise CorrectionRuleError('an unnecessary change has a replacement')
        elif not replacement:
            raise CorrectionRuleError(f'a {change.operation} change has no replacement')
        if not change.note.strip():
            raise CorrectionRuleError('a change has an empty note')
        _check_rule(change, request, rules)
        changes.append(
            change.model_copy(
                update={'last': last, 'replacement': replacement, 'note': change.note.strip()}
            )
        )
    # Words at even places and the gaps before them at odd ones: changes mustn't share any
    spans = sorted((_span(c), c) for c in changes)
    for (previous, _), (current, _) in zip(spans, spans[1:], strict=False):
        if current[0] <= previous[1]:
            raise CorrectionRuleError('two changes overlap')
    return [c for _, c in spans]


def _span(change: Change) -> tuple[int, int]:
    if change.operation == 'missing':
        return (2 * change.first - 1, 2 * change.first - 1)
    assert change.last is not None
    return (2 * change.first, 2 * change.last)


def _check_rule(change: Change, request: CorrectionRequest, rules: dict[int, OfferedRule]) -> None:
    if change.rule is not None and change.new_rule is not None:
        raise CorrectionRuleError('a change has both a rule and a new rule')
    if change.rule is None and change.new_rule is None:
        if change.type != 'spelling':
            raise CorrectionRuleError(f'a {change.type} change has no rule')
        return
    if change.rule is not None:
        if change.rule not in rules:
            raise CorrectionRuleError(f'rule {change.rule} was not offered')
        return
    assert change.new_rule is not None
    new = change.new_rule
    if (new.topic is None) == (new.topic_name is None or not new.topic_name.strip()):
        raise CorrectionRuleError('a new rule needs exactly one of topic and topic_name')
    if new.topic is not None and new.topic not in request.topic_ids:
        raise CorrectionRuleError(f'topic {new.topic} was not offered')
    if not new.name.strip():
        raise CorrectionRuleError('a new rule has no name')


# Building the better text


@dataclass(frozen=True)
class PlacedChange:
    """A change with its place in my text and in better, in code points. to_utf16 gives the
    positions the database and the browser use."""

    change: Change
    start: int
    end: int
    better_start: int
    better_end: int
    original: str


def build_better(
    body: str, words: list[MessageWord], changes: list[Change]
) -> tuple[str, list[PlacedChange]]:
    """Applies the checked changes, in text order, to my text:
    - replaced swaps words first to last for the replacement;
    - unnecessary removes them with the space after them, or the one before them when no space
      follows (at the end of the text);
    - missing puts the replacement and a space before word first, or a space and the replacement
      when word first is joined to the one before it (a final full stop) or past the end.
    A message with no whitespace at all (Japanese) gets no spaces added or removed. If my message
    began with a capital letter, so does better."""
    spaced = any(c.isspace() for c in body)
    by_number = {word.w: word for word in words}
    better, pos = '', 0
    placed: list[PlacedChange] = []
    for change in changes:
        if change.operation == 'missing':
            if change.first <= len(words):
                at = by_number[change.first].start
                joined = spaced and at > 0 and not body[at - 1].isspace()
                if joined:
                    insert_text = ' ' + change.replacement
                else:
                    insert_text = change.replacement + (' ' if spaced else '')
            else:
                at = words[-1].end
                insert_text = (' ' if spaced else '') + change.replacement
            better += body[pos:at]
            begin = len(better) + insert_text.index(change.replacement)
            better += insert_text
            placed.append(PlacedChange(change, at, at, begin, begin + len(change.replacement), ''))
            pos = at
            continue
        assert change.last is not None
        start, end = by_number[change.first].start, by_number[change.last].end
        if change.operation == 'replaced':
            better += body[pos:start]
            begin = len(better)
            better += change.replacement
            placed.append(PlacedChange(change, start, end, begin, len(better), body[start:end]))
            pos = end
            continue
        cut_start, cut_end = start, end
        if spaced:
            if cut_end < len(body) and body[cut_end].isspace():
                while cut_end < len(body) and body[cut_end].isspace():
                    cut_end += 1
            else:
                while cut_start > pos and body[cut_start - 1].isspace():
                    cut_start -= 1
        better += body[pos:cut_start]
        placed.append(PlacedChange(change, start, end, len(better), len(better), body[start:end]))
        pos = cut_end
    better += body[pos:]
    return _keep_capital(body, better), placed


def _keep_capital(body: str, better: str) -> str:
    first = next((c for c in body if c.isalpha()), None)
    index = next((i for i, c in enumerate(better) if c.isalpha()), None)
    if first is None or index is None or not first.isupper() or not better[index].islower():
        return better
    upper = better[index].upper()
    if len(upper) != 1 or len(upper.encode('utf-16-le')) != len(better[index].encode('utf-16-le')):
        return better  # positions would move
    return better[:index] + upper + better[index + 1 :]


def _collapsed(text: str) -> str:
    return ' '.join(text.split())


# feats_changed (LOCAL-0908)

FeatsChanged = dict[str, list[str | None]]


@dataclass(frozen=True)
class FormChange:
    """A one-word replacement that kept its lemma: the tagger's view of the new word."""

    feats_changed: FeatsChanged
    lemma: str
    upos: str
    feats: dict[str, str]  # the replacement's full features


def compare_feats(old: Token, new: Token) -> FeatsChanged | None:
    """Each feature that changed, was added or was removed, as [old, new]. None when the
    lemmas differ or nothing changed."""
    if old.lemma != new.lemma:
        return None
    changed: FeatsChanged = {
        name: [old.feats.get(name), new.feats.get(name)]
        for name in sorted(old.feats.keys() | new.feats.keys())
        if old.feats.get(name) != new.feats.get(name)
    }
    return changed or None


async def form_changes(
    placed: list[PlacedChange], words: list[MessageWord], better: str, tagger: Tagger | None
) -> dict[int, FormChange]:
    """By item position: the replaced items whose one word became one word of the same lemma
    with different features, compared by the tagger. Nothing for a language without one."""
    if tagger is None:
        return {}
    candidates = [
        (position, item)
        for position, item in enumerate(placed)
        if item.change.operation == 'replaced' and item.change.first == item.change.last
    ]
    if not candidates:
        return {}
    better_words = await number_words(better, tagger)
    by_number = {word.w: word for word in words}
    out: dict[int, FormChange] = {}
    for position, item in candidates:
        old = by_number[item.change.first].token
        inside = [
            w for w in better_words if item.better_start <= w.start and w.end <= item.better_end
        ]
        if old is None or len(inside) != 1 or inside[0].token is None:
            continue  # a rewrite of several words: no one word to compare
        new = inside[0].token
        changed = compare_feats(old, new)
        if changed is not None:
            out[position] = FormChange(changed, new.lemma, new.upos, dict(new.feats))
    return out


# The job


@dataclass(frozen=True)
class LearnerMessage:
    """What the job needs to know about the message it checks."""

    body: str
    user_language_id: uuid.UUID
    language_code: str
    language_name: str
    level: str
    gloss_language_name: str
    context: str | None  # the partner message right before mine


async def correct_message(
    message_id: uuid.UUID, *, llm: LLM, settings: Settings, session_factory: SessionFactory
) -> None:
    try:
        async with session_factory() as session:
            try:
                await _correct(session, message_id, llm=llm, settings=settings)
            except BaseException:
                await session.rollback()
                raise
    except FAILURES as error:
        logger.warning(
            'Correction of message %s failed: %s: %s',
            message_id,
            type(error).__name__,
            error,
            extra={'event': 'correction_failed', 'message_id': str(message_id)},
        )
    except Exception:
        logger.exception('Correction job for message %s failed unexpectedly', message_id)


async def _correct(
    session: AsyncSession, message_id: uuid.UUID, *, llm: LLM, settings: Settings
) -> None:
    if await session.get(Correction, message_id) is not None:
        return  # already corrected
    learner = await _load(session, message_id)
    if learner is None:
        logger.warning('Correction job: message %s is not a learner message', message_id)
        return
    tagger = local_tagger_for(learner.language_code)
    words = await number_words(learner.body, tagger)
    if not words:
        return
    request = build_correction_request(
        language_name=learner.language_name,
        level=learner.level,
        gloss_language=learner.gloss_language_name,
        words=words,
        topics=await offered_topics(session, learner.language_code, learner.user_language_id),
        context=learner.context,
    )
    answer = await llm.parse(
        model=settings.correction_model,
        system=request.system,
        messages=[{'role': 'user', 'content': request.content}],
        output_format=CorrectionAnswer,
        max_tokens=MAX_CORRECTION_TOKENS,
        effort='low',
    )
    changes = check_answer(request, answer)
    if not changes:
        return  # already natural: nothing to save
    better, placed = build_better(learner.body, words, changes)
    if _collapsed(better) == _collapsed(learner.body):
        raise CorrectionRuleError('the changes leave the message as it was')
    forms = await form_changes(placed, words, better, tagger)
    saved = await _save(
        session,
        message_id=message_id,
        body=learner.body,
        better=better,
        placed=placed,
        forms=forms,
        request=request,
        language_code=learner.language_code,
        model=settings.correction_model,
    )
    if saved:
        await log_form_evidence(
            session,
            user_language_id=learner.user_language_id,
            message_id=message_id,
            language_code=learner.language_code,
            evidence=[
                FormEvidence(
                    lemma=form.lemma,
                    upos=form.upos,
                    wrote=placed[position].original,
                    needed=placed[position].change.replacement,
                    feats=form.feats,
                )
                for position, form in sorted(forms.items())
            ],
        )


async def offered_topics(
    session: AsyncSession, language_code: str, user_language_id: uuid.UUID
) -> list[OfferedTopic]:
    """The language's topics with their rules, oldest first. Past RULE_CUTOFF rules, to keep
    the prompt short, only the topics my earlier corrections used keep their rules; the others
    are sent by name (LOCAL-0907)."""
    points = (
        await session.scalars(
            select(GrammarPoint)
            .where(GrammarPoint.language_code == language_code)
            .order_by(GrammarPoint.id)
        )
    ).all()
    rules: dict[int, list[OfferedRule]] = {}
    for point in points:
        if point.parent_id is not None and point.mistake_type_id is not None:
            rules.setdefault(point.parent_id, []).append(
                OfferedRule(point.id, point.name, MISTAKE_CODES[point.mistake_type_id - 1])
            )
    count = sum(len(r) for r in rules.values())
    if count <= RULE_CUTOFF:
        return [
            OfferedTopic(point.id, point.name, rules.get(point.id, []))
            for point in points
            if point.parent_id is None
        ]
    used = await _topics_i_used(session, user_language_id)
    logger.info(
        'Correction prompt for %s: %d rules is past the cut-off of %d, sending the rules of %d '
        'topics only',
        language_code,
        count,
        RULE_CUTOFF,
        len(used),
        extra={'event': 'correction_rule_cutoff', 'language_code': language_code, 'rules': count},
    )
    return [
        OfferedTopic(point.id, point.name, rules.get(point.id, []) if point.id in used else None)
        for point in points
        if point.parent_id is None
    ]


async def _topics_i_used(session: AsyncSession, user_language_id: uuid.UUID) -> set[int]:
    """The topics of the rules my earlier corrections, in this language, were tagged with."""
    rows = await session.scalars(
        select(GrammarPoint.parent_id)
        .distinct()
        .join(CorrectionItem, CorrectionItem.grammar_point_id == GrammarPoint.id)
        .join(Message, Message.id == CorrectionItem.correction_id)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.user_language_id == user_language_id)
    )
    return {topic for topic in rows if topic is not None}


async def _save(
    session: AsyncSession,
    *,
    message_id: uuid.UUID,
    body: str,
    better: str,
    placed: list[PlacedChange],
    forms: dict[int, FormChange],
    request: CorrectionRequest,
    language_code: str,
    model: str,
) -> bool:
    """The correction, its items and any grammar point they add, in one transaction. False when
    another run saved it first."""
    inserted = await session.scalar(
        insert(Correction)
        .values(
            message_id=message_id,
            better=better,
            model=model,
            prompt_version=CORRECTION_PROMPT_VERSION,
        )
        .on_conflict_do_nothing(index_elements=[Correction.message_id])
        .returning(Correction.message_id)
    )
    if inserted is None:
        await session.rollback()
        return False
    for position, item in enumerate(placed):
        change = item.change
        session.add(
            CorrectionItem(
                correction_id=message_id,
                position=position,
                operation=CorrectionOp(change.operation),
                start=utf16_offset(body, item.start),
                end=utf16_offset(body, item.end),
                better_start=utf16_offset(better, item.better_start),
                better_end=utf16_offset(better, item.better_end),
                original=item.original,
                replacement=change.replacement,
                mistake_type_id=mistake_type_id(change.type),
                grammar_point_id=await _grammar_point(
                    session, change, language_code=language_code, model=model
                ),
                note=change.note,
                feats_changed=forms[position].feats_changed if position in forms else None,
            )
        )
    await session.commit()
    return True


async def _grammar_point(
    session: AsyncSession, change: Change, *, language_code: str, model: str
) -> int | None:
    """The change's rule: the offered one, or the new one it names, added with its topic when
    that's new too. What Claude adds is active at once (Q11)."""
    if change.new_rule is None:
        return change.rule
    new = change.new_rule
    claude = {
        'source': GrammarPointSource.claude,
        'model': model,
        'prompt_version': CORRECTION_PROMPT_VERSION,
    }
    topic = new.topic
    if topic is None:
        assert new.topic_name is not None
        topic = await ensure_grammar_point(
            session, language_code=language_code, name=new.topic_name.strip(), **claude
        )
    return await ensure_grammar_point(
        session,
        language_code=language_code,
        name=new.name.strip(),
        parent_id=topic,
        mistake_type=change.type,
        **claude,
    )


async def _load(session: AsyncSession, message_id: uuid.UUID) -> LearnerMessage | None:
    row = (
        await session.execute(
            select(Message, Conversation, UserLanguage, User, Language)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .join(UserLanguage, UserLanguage.id == Conversation.user_language_id)
            .join(User, User.id == UserLanguage.user_id)
            .join(Language, Language.code == UserLanguage.language_code)
            .where(Message.id == message_id)
        )
    ).first()
    if row is None:
        return None
    message, conversation, user_language, user, language = row
    if message.role != MessageRole.learner:
        return None
    gloss_language_name = await session.scalar(
        select(Language.name).where(Language.code == user.gloss_language)
    )
    context = await session.scalar(
        select(Message.body)
        .where(
            Message.conversation_id == conversation.id,
            Message.role == MessageRole.partner,
            Message.created_at < message.created_at,
        )
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    return LearnerMessage(
        body=message.body,
        user_language_id=user_language.id,
        language_code=language.code,
        language_name=language.name,
        level=str(user_language.level),
        gloss_language_name=gloss_language_name or user.gloss_language,
        context=context,
    )
