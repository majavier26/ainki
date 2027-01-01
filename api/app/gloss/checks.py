"""The rules the gloss answer must follow that structured outputs can't enforce (LOCAL-0702).
A broken rule raises GlossRuleError, which counts as a gloss failure (LOCAL-0705)."""

from app.prompts.gloss import GlossAnswer, GlossRequest, lookup_upos


class GlossRuleError(Exception):
    """The answer parsed, but broke a rule. The message is sent back to the model on retry."""


def check_answer(request: GlossRequest, answer: GlossAnswer) -> None:
    offered = {
        (lexeme.lemma, lexeme.upos): {k.sense for k in lexeme.senses} for lexeme in request.known
    }
    expected = [request.position(s) for s in range(len(request.sentences))]
    got = [sentence.position for sentence in answer.sentences]
    if sorted(got) != expected:
        raise GlossRuleError(
            f'Answer every sentence once: expected positions {expected}, got {got}'
        )

    seen: set[int] = set()
    for sentence in answer.sentences:
        index = sentence.position - 1
        sent = {w for w, ref in request.words.items() if ref.sentence == index}
        answered = [word.w for word in sentence.words]
        if sorted(answered) != sorted(sent):
            raise GlossRuleError(
                f'Sentence {sentence.position}: answer each of its words once, by number: '
                f'expected {sorted(sent)}, got {sorted(answered)}'
            )
        seen.update(answered)
        if not sentence.translation.strip():
            raise GlossRuleError(f'Sentence {sentence.position}: the translation is empty')
        _check_groups(sentence.position, request.groups[index], [g.words for g in sentence.groups])
        for group in sentence.groups:
            if not group.gloss.strip():
                raise GlossRuleError(f'Group {group.words}: the gloss is empty')
        for word in sentence.words:
            token = request.words[word.w].token
            if not word.gloss.strip():
                raise GlossRuleError(f'Word {word.w}: the gloss is empty')
            if (word.sense is None) == (word.new_sense is None):
                raise GlossRuleError(f'Word {word.w}: give exactly one of sense and new_sense')
            lemma = word.lemma.strip() if word.lemma and word.lemma.strip() else token.lemma
            key = (lemma, lookup_upos(token.upos))
            if word.sense is not None and word.sense not in offered.get(key, set()):
                raise GlossRuleError(
                    f'Word {word.w}: sense {word.sense} was not offered for {lemma!r}. '
                    'Pick an offered sense or use new_sense'
                )
            if word.new_sense is not None:
                glosses = word.new_sense.glosses
                if not 1 <= len(glosses) <= 4 or any(not g.strip() for g in glosses):
                    raise GlossRuleError(f'Word {word.w}: new_sense needs 1 to 4 non-empty glosses')


def _check_groups(position: int, sent: list[list[int]], answered: list[list[int]]) -> None:
    """Every answer group is one request group, or neighbouring request groups joined whole,
    and together they hold every word once."""
    words = [w for group in answered for w in group]
    if sorted(words) != sorted(w for group in sent for w in group):
        raise GlossRuleError(f'Sentence {position}: put every word in exactly one group')
    index_of = {w: i for i, group in enumerate(sent) for w in group}
    for group in answered:
        runs = sorted({index_of[w] for w in group})
        if runs != list(range(runs[0], runs[-1] + 1)):
            raise GlossRuleError(f'Group {group}: only neighbouring groups may be joined')
        whole = {w for i in runs for w in sent[i]}
        if set(group) != whole:
            raise GlossRuleError(f'Group {group}: never split a group you were given')
