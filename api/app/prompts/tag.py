"""The tagging prompt for languages without a tagger (LOCAL-0701). Change the version whenever
the text changes."""

import json

TAG_PROMPT_VERSION = 'tag-v1'
# The template's SHA-256. tests/test_prompt_versions.py fails when the text changes without it:
# bump the version, then update this
TAG_PROMPT_SHA256 = 'db5d66573773dac4cb90685f39e5032c6940287d63997d7236ae62026f5d4fc4'

TAG_SYSTEM = """You split {language_name} text into sentences and words, and tag every word.
Copy every sentence and every word exactly as written, in order: never correct, translate or \
normalise them. Punctuation marks are tokens of their own.
For every token give its base form (lemma), its Universal Dependencies part of speech, and its \
grammatical features as Name=Value strings in Universal Dependencies style, such as Number=Plur."""


def tag_system(language_name: str) -> str:
    return TAG_SYSTEM.format(language_name=language_name)


def tag_request(language_name: str, text: str) -> str:
    return json.dumps({'language': language_name, 'text': text}, ensure_ascii=False)
