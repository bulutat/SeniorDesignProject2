"""Free questions: the LLM may only answer from a table of our own products (decision 25).

The table holds the whole category (MAX_CONTEXT is above a category's size), the products the question
names (brand or model words) first; a shorter table once missed the answer when it was not among the
best-scored. The model must answer in JSON with the ids it used; ids
that are not in the table are dropped, so it cannot point the user to a product we do not have.
"""

from __future__ import annotations

import json
import math
import re

import pandas as pd

from greenchoice.preprocess.text import tr_lower

MAX_CONTEXT = 250  # a category has 200 products; a lite model reads them in 1-2 s
MAX_PRODUCTS = 3
MAX_REPLY_CHARS = 1500
LANGUAGE_NAMES = {"tr": "Turkish", "en": "English", "de": "German"}

SYSTEM = """You are GreenChoice's shopping assistant for household appliances sold in Turkey.
Answer ONLY from the product table in the user message. It comes from our own database: price in TL,
EU energy class (2021 scale, A best), capacity (litres for refrigerators, kg for washing
machines), noise in dB, overall score 0-100 and its label, user rating 1-5 with the number of
ratings, number of reviews we read, and the estimated lifetime cost in TL. "-" means we do not know.
Rules:
- Never invent products, prices, specifications or facts that are not in the table.
- If the question needs information that is not in the table (a column we do not have, or "-" for
  the products), say plainly that our data does not include it. Do not answer a different question
  instead, such as recommending by score when asked about noise.
- Write product names and model codes exactly as they appear in the table; never shorten or alter
  a model code.
- Recommend at most 3 products and say why in one short sentence each, using the table's numbers.
- No financial, legal or medical advice; do not promise discounts, stock or delivery.
- Reply in {language}, in at most 120 words, plain text without markdown.
- Output a single JSON object and nothing else: {{"reply": "<text>", "product_ids": ["<id>", ...]}}
  where product_ids lists the table ids you recommend, best first (empty if none)."""


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[0-9a-zçğıöşü]+", tr_lower(text)) if len(w) >= 3]


def context_products(df: pd.DataFrame, message: str, limit: int = MAX_CONTEXT) -> pd.DataFrame:
    """Products the question names first (more matching words first), then the best-scored."""
    words = set(_words(message))
    haystack = (df["brand"].fillna("") + " " + df["name"].fillna("") + " " + df["model_code"].fillna(""))
    hits = haystack.map(lambda text: len(words & set(_words(text))))
    ranked = df.assign(_hits=hits).sort_values(["_hits", "score", "product_id"], ascending=[False, False, True],
                                               kind="stable")
    return ranked.head(limit).drop(columns="_hits")


def _fmt(value, digits: int = 0) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "-"
    return f"{value:.{digits}f}" if isinstance(value, int | float) else str(value)


def context_table(df: pd.DataFrame) -> str:
    rating = pd.to_numeric(df["rating_avg"], errors="coerce").fillna(
        pd.to_numeric(df["review_rating_avg"], errors="coerce"))
    lines = [("id | product | price_tl | energy_class | capacity | noise_db | score | label | rating"
              " | ratings | reviews_read | lifetime_cost_tl")]
    for (_, row), stars in zip(df.iterrows(), rating, strict=True):
        lines.append(" | ".join([
            str(row["product_id"]), str(row["name"]), _fmt(row.get("price_tl")), _fmt(row.get("energy_class")),
            _fmt(row.get("capacity")), _fmt(row.get("noise_db")), _fmt(row["score"], 1), str(row["label"]), _fmt(stars, 1), _fmt(row.get("rating_count")),
            _fmt(row.get("n_reviews")), _fmt(row.get("tco_tl"))]))
    return "\n".join(lines)


def build_prompt(message: str, table: str, lang: str, category_name: str | None) -> tuple[str, str]:
    system = SYSTEM.format(language=LANGUAGE_NAMES.get(lang, "Turkish"))
    scope = f"Category: {category_name}\n" if category_name else ""
    return system, f"{scope}Product table:\n{table}\n\nUser question:\n{message}"


def parse_reply(text: str, allowed: set[str]) -> tuple[str, list[str]]:
    """(reply, ids in the table). Text that is not the expected JSON is shown as it is, with no ids."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("reply"), str) or not data["reply"].strip():
        return text.strip()[:MAX_REPLY_CHARS], []
    ids = [i for i in data.get("product_ids") or [] if isinstance(i, str) and i in allowed]
    return data["reply"].strip()[:MAX_REPLY_CHARS], list(dict.fromkeys(ids))[:MAX_PRODUCTS]
