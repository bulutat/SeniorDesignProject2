"""Free questions: the model reads the question, our code finds the products and writes the answer.

Replaces the first design (decision 25), where the model got a table of the whole category and did
the filtering, ranking and counting itself (decision 30). The API and eval-chat both use `ask`.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from greenchoice.chat.intent import SYSTEM, Intent, parse_intent, user_prompt
from greenchoice.chat.llm import TextGenerator
from greenchoice.chat.replies import write_reply
from greenchoice.chat.search import search


@dataclass(frozen=True)
class Answer:
    reply: str
    ids: list[str]
    compare: bool
    intent: Intent | None  # None: the model's output was not the agreed structure


def answer_for(intent: Intent | None, products: pd.DataFrame, lang: str, category: str | None) -> Answer:
    """products: every category; a category named in the question wins over the open one."""
    if intent is None or intent.kind != "search":
        return Answer(write_reply(intent, None, lang, category), [], False, intent)
    category = intent.category or category
    found = search(products if category is None else products[products["category"] == category], intent)
    return Answer(write_reply(intent, found, lang, category), found.ids,
                  len(intent.models) == 2 and len(found.ids) == 2, intent)


def ask(llm: TextGenerator, products: pd.DataFrame, message: str, lang: str, category: str | None) -> Answer:
    """Raises LlmError when the model cannot be reached."""
    return answer_for(parse_intent(llm.generate(SYSTEM, user_prompt(message, category))), products, lang, category)
