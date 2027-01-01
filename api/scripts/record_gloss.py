"""Records the gloss job's happy-path answer from the real model, for the tests (LOCAL-0705).

    cd api
    uv run python -m scripts.record_gloss "Eso es muy serio. Por favor ve a urgencias ahora mismo."

Needs the key for AI_PROVIDER in api/.env, and spends a fraction of a cent. CI never runs it.
It tags the Spanish text with spaCy, groups it, offers no known words (like an empty
dictionary), and writes the checked answer to tests/fixtures/llm/gloss/happy_path.json."""

import asyncio
import sys
from pathlib import Path

from app.gloss.checks import check_answer
from app.gloss.grouping import group_words
from app.gloss.taggers.spacy_es import spanish_tagger
from app.llm import get_llm
from app.prompts.gloss import GlossAnswer, SentenceToGloss, build_gloss_request
from app.settings import get_settings

FIXTURE = Path(__file__).resolve().parent.parent / 'tests/fixtures/llm/gloss/happy_path.json'


async def main(text: str) -> None:
    settings = get_settings()
    llm = get_llm(settings)
    tagged = await spanish_tagger().tag(text)
    request = build_gloss_request(
        language_name='Spanish',
        level='B1',
        gloss_language='English',
        sentences=[SentenceToGloss(s, group_words(s)) for s in tagged],
        known=[],
    )
    answer = await llm.parse(
        model=settings.gloss_model,
        system=request.system,
        messages=[{'role': 'user', 'content': request.content}],
        output_format=GlossAnswer,
        max_tokens=8000,
        effort='medium',
    )
    check_answer(request, answer)
    FIXTURE.write_text(answer.model_dump_json(indent=2, exclude_none=True) + '\n', encoding='utf-8')
    print(f'Wrote {FIXTURE} with {settings.gloss_model}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: uv run python -m scripts.record_gloss "<Spanish text>"')
    asyncio.run(main(sys.argv[1]))
