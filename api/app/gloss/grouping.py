"""Step 2 of the gloss job (LOCAL-0707): group words by rules on spaCy's parse.

Every word starts as its own group. Each join rule may join a token to one other token (usually
its head), and the rules run until nothing more joins, since one join can make another possible
(`he comido` first, then `lo`, then `no`). A join happens only when every word between the two is
already in the new group, so a group never has a hole. A sentence without a parse (the model
fallback) skips the rules: one word per group. Punctuation is never grouped.

Each rule is one small named function, returning the i of the token to join to, or None. Rules
that spaCy's labels get wrong on chat text look at the words instead, as each docstring says."""

from collections.abc import Callable

from app.gloss.tagging import TaggedSentence, Token

NOT_WORDS = frozenset({'PUNCT', 'SYM', 'SPACE'})
VERBS = frozenset({'VERB', 'AUX'})
CLITIC_RELATIONS = frozenset({'obj', 'iobj'})
# Forms of ir that take `a` + infinitive. Matched on the words: spaCy misreads some (`Vas`)
IR_FORMS = frozenset(
    'voy vas va vamos vais van iba ibas íbamos ibais iban fui fuiste fue fuimos fuisteis fueron '
    'vaya vayas vayamos vayáis vayan iré irás irá iremos iréis irán iría irías iríamos iríais '
    'irían'.split()
)

Rule = Callable[[TaggedSentence, Token], int | None]


def is_word(token: Token) -> bool:
    return token.upos not in NOT_WORDS and bool(token.text.strip())


def _head(sentence: TaggedSentence, token: Token) -> Token | None:
    return None if token.head is None else sentence.tokens[token.head]


def _next_word(sentence: TaggedSentence, token: Token) -> Token | None:
    following = sentence.tokens[token.i + 1 :]
    return following[0] if following and is_word(following[0]) else None


def _previous_word(sentence: TaggedSentence, token: Token) -> Token | None:
    return (
        sentence.tokens[token.i - 1]
        if token.i > 0 and is_word(sentence.tokens[token.i - 1])
        else None
    )


def article(sentence: TaggedSentence, token: Token) -> int | None:
    """An article to its noun: `la verdad`. Other determiners (`mi`, `este`) keep their gloss."""
    head = _head(sentence, token)
    if (
        token.dep == 'det'
        and token.feats.get('PronType') == 'Art'
        and head
        and head.upos in {'NOUN', 'PROPN'}
    ):
        return head.i
    return None


def clitic(sentence: TaggedSentence, token: Token) -> int | None:
    """An unstressed object or reflexive pronoun to its verb: `te acompañe`, `se enojaría`.
    Not a stressed pronoun after a preposition (`a él`), and not a subject pronoun."""
    head = _head(sentence, token)
    relation = token.dep or ''
    if (
        token.upos == 'PRON'
        and token.feats.get('PronType') == 'Prs'
        and token.feats.get('Case') != 'Nom'
        and token.feats.get('PrepCase') != 'Pre'
        and (relation in CLITIC_RELATIONS or relation.startswith('expl'))
        and head
        and head.upos in VERBS
    ):
        return head.i
    return None


def negation(sentence: TaggedSentence, token: Token) -> int | None:
    """`no` to its verb, when it comes before it: `no intentes`, `no lo he comido`. spaCy
    sometimes attaches `no` to a pronoun before the verb, so this climbs up to two steps from
    its head to find the verb."""
    if token.feats.get('Polarity') != 'Neg':
        return None
    head = _head(sentence, token)
    for _ in range(3):
        if head is None or head.upos in VERBS:
            break
        head = _head(sentence, head)
    if head and head.upos in VERBS and token.i < head.i:
        return head.i
    return None


def emphatic_subject(sentence: TaggedSentence, token: Token) -> int | None:
    """A subject pronoun right after a verb: `sacarlo tú`. Matched on the words, since spaCy
    often labels the pronoun an object."""
    before = _previous_word(sentence, token)
    if (
        token.upos == 'PRON'
        and token.feats.get('PronType') == 'Prs'
        and token.feats.get('Case') == 'Nom'
        and before
        and before.upos == 'VERB'
    ):
        return before.i
    return None


def personal_a(sentence: TaggedSentence, token: Token) -> int | None:
    """The personal *a* to its person: `a alguien`, `a María`. Only before a pronoun or a proper
    name that's the verb's object, since spaCy labels places objects too (`ve a urgencias`)."""
    head = _head(sentence, token)
    verb = _head(sentence, head) if head else None
    if (
        token.text.lower() == 'a'
        and token.upos == 'ADP'
        and head
        and head.dep in CLITIC_RELATIONS
        and head.upos in {'PRON', 'PROPN'}
        and verb
        and verb.upos in VERBS
    ):
        return head.i
    return None


def intensifier(sentence: TaggedSentence, token: Token) -> int | None:
    """*qué* or *cuán* right before an adjective: `¡Qué bonito!`."""
    after = _next_word(sentence, token)
    if token.text.lower() in {'qué', 'cuán'} and after and after.upos == 'ADJ':
        return after.i
    return None


def compound_tense(sentence: TaggedSentence, token: Token) -> int | None:
    """*haber* to its participle: `he comido`, `lo he visto` (Q12)."""
    head = _head(sentence, token)
    if (
        token.lemma == 'haber'
        and token.dep == 'aux'
        and head
        and head.feats.get('VerbForm') == 'Part'
    ):
        return head.i
    return None


def ir_a(sentence: TaggedSentence, token: Token) -> int | None:
    """The *a* after a form of *ir* that comes before an infinitive, to *ir*: `vas a · ver` (Q12).
    The infinitive stays its own group. Matched on the words: the parse attaches *a* to the
    infinitive, and spaCy misreads some forms of *ir*."""
    before = _previous_word(sentence, token)
    after = _next_word(sentence, token)
    if (
        token.text.lower() == 'a'
        and before
        and (before.lemma == 'ir' or before.text.lower() in IR_FORMS)
        and after
        and after.feats.get('VerbForm') == 'Inf'
    ):
        return before.i
    return None


RULES: tuple[Rule, ...] = (
    article,
    clitic,
    negation,
    emphatic_subject,
    personal_a,
    intensifier,
    compound_tense,
    ir_a,
)


def group_words(sentence: TaggedSentence) -> list[list[Token]]:
    """The sentence's words in groups, in order. Punctuation is left out."""
    words = [t for t in sentence.tokens if is_word(t)]
    group_of: dict[int, frozenset[int]] = {t.i: frozenset({t.i}) for t in words}
    if sentence.parsed:
        changed = True
        while changed:
            changed = False
            for token in words:
                for rule in RULES:
                    target = rule(sentence, token)
                    if target is None or target not in group_of:
                        continue
                    if _join(sentence, group_of, token.i, target):
                        changed = True
    groups = sorted(set(group_of.values()), key=min)
    return [[sentence.tokens[i] for i in sorted(group)] for group in groups]


def _join(sentence: TaggedSentence, group_of: dict[int, frozenset[int]], a: int, b: int) -> bool:
    if group_of[a] == group_of[b]:
        return False
    merged = group_of[a] | group_of[b]
    between = [t.i for t in sentence.tokens[min(merged) : max(merged) + 1] if is_word(t)]
    if any(i not in merged for i in between):
        return False  # a word in between isn't part of it: no holes
    for i in merged:
        group_of[i] = merged
    return True


def utf16_offset(text: str, index: int) -> int:
    """A Python str index in text as UTF-16 units, the units the contract and JavaScript's
    text.slice() use. 𠮷 is one code point and two UTF-16 units."""
    return len(text[:index].encode('utf-16-le')) // 2
