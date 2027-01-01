# Recorded gloss answers

`GlossAnswer` JSON files that `FakeLLM.parse` returns in the gloss job's tests (LOCAL-0705). Each matches the words and groups spaCy gives for "Eso es muy serio. Por favor ve a urgencias ahora mismo.", numbered across the reply.

- `happy_path.json`: written by hand on 1 Jan 2027, because no API key was available. Replace it with a real answer by running `uv run python -m scripts.record_gloss "Eso es muy serio. Por favor ve a urgencias ahora mismo."` from `api/`, then check that the tests still pass.
- `invented_sense.json`: the happy path with a sense id that was never offered (999).
- `no_joins.json`: a valid answer that joins nothing, leaving *por favor* and *ahora mismo* as separate words.
