"""Quick actions: answered from our own scored data, never by the LLM (decision 25).

Each action turns the products of one category into at most three ids, deterministically (ties
broken by product id), so the same data always gives the same answer and costs nothing.
"""

from __future__ import annotations

import json
from typing import Literal

import pandas as pd

QuickAction = Literal["energy", "rating", "value", "compare", "under_15000", "class_a", "rating_48"]
TOP_N = 3
MIN_RATINGS = 10  # a 5.0 from three ratings is not "highly rated"
CHEAP_TL = 15000


def _rating(df: pd.DataFrame) -> pd.Series:
    return pd.to_numeric(df["rating_avg"], errors="coerce").fillna(
        pd.to_numeric(df["review_rating_avg"], errors="coerce"))


def _rated(df: pd.DataFrame) -> pd.DataFrame:
    counts = pd.to_numeric(df["rating_count"], errors="coerce").fillna(0)
    return df.assign(_rating=_rating(df), _count=counts)[(counts >= MIN_RATINGS) & _rating(df).notna()]


def _top(df: pd.DataFrame, by: list[str], n: int = TOP_N) -> list[str]:
    ordered = df.sort_values([*by, "product_id"], ascending=[False] * len(by) + [True], kind="stable")
    return ordered["product_id"].head(n).tolist()


def pick(df: pd.DataFrame, action: QuickAction) -> list[str]:
    """df: product_features joined with scores (score, label, sub_scores_json), one category."""
    if df.empty:
        return []
    if action == "energy":
        energy = df["sub_scores_json"].map(lambda s: json.loads(s).get("energy_efficiency", 0.0))
        return _top(df.assign(_energy=energy), ["_energy", "score"])
    if action == "rating":
        return _top(_rated(df), ["_rating", "_count"])
    if action == "value":  # most score per lira among the better half, so cheap but poor ones stay out
        price = pd.to_numeric(df["price_tl"], errors="coerce")
        good = df[(df["score"] >= df["score"].median()) & (price > 0)]
        return _top(good.assign(_per_lira=good["score"] / price[good.index]), ["_per_lira"])
    if action == "compare":
        return _top(df, ["score"], n=2)
    if action == "under_15000":
        price = pd.to_numeric(df["price_tl"], errors="coerce")
        return _top(df[price <= CHEAP_TL], ["score"])
    if action == "class_a":
        return _top(df[df["energy_class"] == "A"], ["score"])
    if action == "rating_48":
        rated = _rated(df)
        return _top(rated[rated["_rating"] >= 4.8], ["score"])
    raise ValueError(f"bilinmeyen hızlı işlem: {action}")
