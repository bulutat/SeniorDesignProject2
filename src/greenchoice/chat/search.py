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
           "lifetime_cost_tl": "tco_tl"}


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


_FOLD = str.maketrans("çğıöşü", "cgiosu")


def _plain(text) -> str:
    """"SIEMENS", "Siemens" and "Arcelik", "Arçelik" compare equal; spaces and dashes are dropped."""
    return re.sub(r"[^0-9a-z]", "", tr_lower("" if pd.isna(text) else str(text)).translate(_FOLD))


def _values(df: pd.DataFrame, name: str, rated: bool = False) -> pd.Series:
    if name != "rating":
        return pd.to_numeric(df[COLUMNS[name]], errors="coerce")
    stars = _rating(df)
    counts = pd.to_numeric(df["rating_count"], errors="coerce").fillna(0)
    return stars.where(counts >= MIN_RATINGS) if rated else stars


def _named(df: pd.DataFrame, models: list[str]) -> tuple[pd.Series, list[str]]:
    """Products whose name or model code contains a model; models nobody has are returned."""
    text = (df["name"].fillna("") + " " + df["model_code"].fillna("")).map(_plain)
    keep, missing = pd.Series(False, index=df.index), []
    for model in models:
        key = _plain(model)
        hit = text.str.contains(key, regex=False) if len(key) >= 3 else pd.Series(False, index=df.index)
        if hit.any():
            keep |= hit
        else:
            missing.append(model)
    return keep, missing


def _ranked(df: pd.DataFrame, values: pd.Series, ascending: bool) -> pd.DataFrame:
    return (df.assign(_v=values).dropna(subset=["_v"])
            .sort_values(["_v", "score", "product_id"], ascending=[ascending, False, True], kind="stable"))


def search(df: pd.DataFrame, intent: Intent) -> Found:
    """df: product_features joined with scores (score, label), the products to choose from."""
    total, brand = len(df), df["brand"].map(_plain)
    wanted = {_plain(b): b for b in intent.brands}
    missing = [name for key, name in wanted.items() if not (brand == key).any()]
    keep = pd.Series(True, index=df.index)
    if wanted:
        keep &= brand.isin(wanted)
    keep &= ~brand.isin({_plain(b) for b in intent.exclude_brands})
    if intent.energy_classes:
        keep &= df["energy_class"].isin(intent.energy_classes)
    if intent.models:
        named, unknown_models = _named(df, intent.models)
        keep &= named
        missing += unknown_models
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
        return Found([], total, len(found), unknown=unknown, missing_names=missing)
    if len(wanted) > 1 and intent.sort is None:  # "Samsung or Bosch?": the best of each brand comes first
        first = ranked[~ranked["brand"].map(_plain).duplicated()]
        ranked = pd.concat([first, ranked.drop(first.index)])
    best = ranked["_v"].iloc[0]
    return Found(ranked["product_id"].head(TOP_N).tolist(), total, len(found), len(ranked), float(best),
                 int((ranked["_v"] == best).sum()), unknown, missing)
