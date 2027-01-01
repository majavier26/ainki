# Recorded correction answers

`CorrectionAnswer` JSON files that `FakeLLM.parse` returns in the correction job's tests (S1-04). All were **written by hand on 1 Jan 2027**, because no API key was available. Word numbers follow the words spaCy's `es_core_news_md` gives, punctuation included.

Rule and topic ids are made by the database, so a fixture may name a rule by its text instead: a string `rule`, or a string `new_rule.topic`, is replaced with that grammar point's id (in Spanish) by `recorded()` in `tests/test_corrections.py` before the answer is validated.

- `yo_quiero.json`: `Yo quiero que visito Kioto y Tokio.` → `Quiero visitar Kioto y Tokio.`: `Yo` is unnecessary, under a new rule and a new topic (Subject pronouns), and `que visito` is replaced with `visitar` (seeded rule).
- `natural.json`: the message is already natural.
- `overlap.json`: two changes that share word 4. Refused.
- `unknown_rule.json`: a rule id that was never offered (999999). Refused.
- `si_decia.json`: `Si yo decía la verdad, ella se enojaría.`: `decía` → `dijera` (seeded rule).
- `la_problema.json`: `La problema es grande.`: `La` → `El` (seeded rule).

To replace one with a real answer, run the job against the same sentence with a key, then map its rule ids back to names.
