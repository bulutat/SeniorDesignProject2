"""Free questions: the model reads the question, our code finds the products and writes the answer.

Replaces the first design (decision 25), where the model got a table of the whole category and did
the filtering, ranking and counting itself (decision 30). The API and eval-chat both use `ask`.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from greenchoice.chat.intent import SYSTEM, Intent, parse_intent, user_prompt
from greenchoice.chat.llm import TextGenerator
from greenchoice.chat.replies import write_medians, write_reply
from greenchoice.chat.search import category_medians, plain, search

COMPARABLE = {"price_tl", "annual_kwh", "lifetime_cost_tl", "noise_db", "rating"}  # mean the same in both categories


@dataclass(frozen=True)
class Answer:
    reply: str
    ids: list[str]
    compare: bool
    intent: Intent | None  # None: the model's output was not the agreed structure


def answer_for(intent: Intent | None, products: pd.DataFrame, lang: str, category: str | None) -> Answer:
    """products: every category; a category named in the question wins over the open one."""
    if intent is not None and intent.kind == "compare_categories" and intent.sort and intent.sort.field in COMPARABLE:
        medians = category_medians(products, intent.sort.field)
        if len(medians) == 2:
            return Answer(write_medians(intent.sort.field, medians, lang), [], False, intent)
    if intent is None or intent.kind != "search":
        return Answer(write_reply(intent, None, lang, category), [], False, intent)
    category = intent.category or category
    found = search(products if category is None else products[products["category"] == category], intent)
    return Answer(write_reply(intent, found, lang, category), found.ids, found.pair, intent)


def _in_the_question(intent: Intent | None, message: str) -> Intent | None:
    """The reply repeats `not_applied`, so only the customer's own words may stay in it."""
    if intent is None or not intent.not_applied:
        return intent
    asked = plain(message)
    own = [wish for wish in intent.not_applied if plain(wish) and plain(wish) in asked]
    return intent.model_copy(update={"not_applied": own or [""]})  # "" = a part we cannot quote


def ask(llm: TextGenerator, products: pd.DataFrame, message: str, lang: str, category: str | None) -> Answer:
    """Raises LlmError when the model cannot be reached."""
    intent = _in_the_question(parse_intent(llm.generate(SYSTEM, user_prompt(message, category))), message)
    return answer_for(intent, products, lang, category)
