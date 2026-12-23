"""Applies an Intent to our products: filter, rank and count, with no language model (decision 30).

A product whose value is unknown never meets a condition on it and is never ranked by it; how many
were left out for that reason is part of the result, so the answer can say so. Ties keep the best
score first, then the product id, so the same question on the same data gives the same products.
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass, field

import pandas as pd

from greenchoice.chat.intent import Intent
from greenchoice.chat.quick import MIN_RATINGS, _rating
from greenchoice.preprocess.text import tr_lower

TOP_N = 3
OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
COLUMNS = {"price_tl": "price_tl", "capacity": "capacity", "noise_db": "noise_db", "score": "score",
           "lifetime_cost_tl": "tco_tl", "annual_kwh": "annual_kwh", "water_l": "water_l_per_cycle",
           "warranty_years": "warranty_years", "review_count": "n_reviews"}
MIN_REVIEWS = 5  # a share of complaints from fewer reviews says nothing (as in decision 26)


@dataclass(frozen=True)
class Found:
    ids: list[str]
    total: int  # products searched
    matched: int  # products that meet every condition
    known: int = 0  # of those, how many have the value we rank by
    best_value: float | None = None  # the first product's value in the ranking field
    tied: int = 0  # how many share it
    unknown: dict[str, int] = field(default_factory=dict)  # condition field -> products left out: no value
    missing_names: list[str] = field(default_factory=list)  # brands or models we do not have
    missing_words: list[str] = field(default_factory=list)  # words that no product name has
    pair: bool = False  # ids are one listing of each of the two models asked about


_FOLD = str.maketrans("çğıöşü", "cgiosu")


def plain(text) -> str:
    """"SIEMENS", "Siemens" and "Arcelik", "Arçelik" compare equal; spaces and dashes are dropped."""
    return re.sub(r"[^0-9a-z]", "", tr_lower("" if pd.isna(text) else str(text)).translate(_FOLD))


def _values(df: pd.DataFrame, name: str, rated: bool = False) -> pd.Series:
    if name == "durability_reviews":
        return pd.to_numeric(df["durability_pos"]) - pd.to_numeric(df["durability_neg"])
    if name == "service_complaints":
        return (100 * pd.to_numeric(df["service_issue_rate"])).where(df["n_reviews"] >= MIN_REVIEWS)
    if name != "rating":
        return pd.to_numeric(df[COLUMNS[name]], errors="coerce")
    stars = _rating(df)
    counts = pd.to_numeric(df["rating_count"], errors="coerce").fillna(0)
    return stars.where(counts >= MIN_RATINGS) if rated else stars


def _named(df: pd.DataFrame, models: list[str]) -> dict[str, pd.Series]:
    """For each model: which products have it in their name or model code."""
    text = (df["name"].fillna("") + " " + df["model_code"].fillna("")).map(plain)
    nobody = pd.Series(False, index=df.index)
    keys = {model: plain(model) for model in models}
    return {model: text.str.contains(key, regex=False) if len(key) >= 3 else nobody for model, key in keys.items()}


def _one_of_each(ranked: pd.DataFrame, named: dict[str, pd.Series]) -> pd.DataFrame | None:
    """Two models, often sold as several listings: the first-ranked listing of each, or None."""
    if len(named) != 2:
        return None
    firsts = [ranked.index[hit.loc[ranked.index]][:1] for hit in named.values()]
    if any(len(f) == 0 for f in firsts) or firsts[0][0] == firsts[1][0]:
        return None
    return ranked[ranked.index.isin([f[0] for f in firsts])]


def _ranked(df: pd.DataFrame, values: pd.Series, ascending: bool) -> pd.DataFrame:
    return (df.assign(_v=values).dropna(subset=["_v"])
            .sort_values(["_v", "score", "product_id"], ascending=[ascending, False, True], kind="stable"))


def search(df: pd.DataFrame, intent: Intent) -> Found:
    """df: product_features joined with scores (score, label), the products to choose from."""
    total, brand = len(df), df["brand"].map(plain)
    wanted = {plain(b): b for b in intent.brands}
    missing = [name for key, name in wanted.items() if not (brand == key).any()]
    keep = pd.Series(True, index=df.index)
    if wanted:
        keep &= brand.isin(wanted)
    keep &= ~brand.isin({plain(b) for b in intent.exclude_brands})
    if intent.energy_classes:
        keep &= df["energy_class"].isin(intent.energy_classes)
    named = _named(df, intent.models)
    if named:
        keep &= pd.concat(named.values(), axis=1).any(axis=1)
        missing += [model for model, hit in named.items() if not hit.any()]
    names = df["name"].map(plain)
    words = {word: names.str.contains(plain(word), regex=False) for word in intent.name_words if plain(word)}
    for hit in words.values():
        keep &= hit
    no_word = [word for word, hit in words.items() if not hit.any()]
    unknown = {}
    for name in dict.fromkeys(c.field for c in intent.conditions):
        gone = int((keep & _values(df, name).isna()).sum())
        if gone:
            unknown[name] = gone
    for condition in intent.conditions:
        keep &= OPS[condition.op](_values(df, condition.field), condition.value)
    found = df[keep]
    by = intent.sort.field if intent.sort else "score"
    ranked = _ranked(found, _values(found, by, rated=True), bool(intent.sort) and intent.sort.direction == "asc")
    if ranked.empty:
        return Found([], total, len(found), unknown=unknown, missing_names=missing,
                     missing_words=no_word)
    pair = _one_of_each(ranked, named)
    if pair is None and len(wanted) > 1 and intent.sort is None:  # "Samsung or Bosch?": the best of each brand comes first
        first = ranked[~ranked["brand"].map(plain).duplicated()]
        ranked = pd.concat([first, ranked.drop(first.index)])
    best = ranked["_v"].iloc[0]
    shown = ranked.head(TOP_N) if pair is None else pair
    return Found(shown["product_id"].tolist(), total, len(found), len(ranked), float(best),
                 int((ranked["_v"] == best).sum()), unknown, missing, no_word, pair is not None)


def category_medians(products: pd.DataFrame, name: str) -> dict[str, tuple[float, int]]:
    """The middle value of a field in each category and how many products have it."""
    values = _values(products, name).dropna().groupby(products["category"])
    return {category: (float(v.median()), len(v)) for category, v in values}
