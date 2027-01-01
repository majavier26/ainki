"""The tagging prompt for languages without a tagger (LOCAL-0701). Change the version whenever
the text changes."""

import json

TAG_PROMPT_VERSION = 'tag-v1'

TAG_SYSTEM = """You split {language_name} text into sentences and words, and tag every word.
Copy every sentence and every word exactly as written, in order: never correct, translate or \
normalise them. Punctuation marks are tokens of their own.
For every token give its base form (lemma), its Universal Dependencies part of speech, and its \
grammatical features as Name=Value strings in Universal Dependencies style, such as Number=Plur."""


def tag_system(language_name: str) -> str:
    return TAG_SYSTEM.format(language_name=language_name)


def tag_request(language_name: str, text: str) -> str:
    return json.dumps({'language': language_name, 'text': text}, ensure_ascii=False)
