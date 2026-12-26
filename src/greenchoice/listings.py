"""The same product listed by another shop (decision 47).

Deliberately strict: the names have to be the same apart from letter case, Turkish characters and
spacing, and no known fact may disagree. A product that another shop names differently is missed.
"""

from __future__ import annotations

import pandas as pd

from greenchoice.preprocess.text import search_key

SHOP_NAMES = {"trendyol": "Trendyol", "hepsiburada": "Hepsiburada", "n11": "n11"}


def shop_name(source: str) -> str:
    return SHOP_NAMES.get(source, source)


def _name_key(name: object) -> str:
    return " ".join(search_key(str(name)).split())


def _conflicts(a: object, b: object) -> bool:
    """A missing value says nothing, so only two known values can disagree."""
    if pd.isna(a) or pd.isna(b):
        return False
    if isinstance(a, str) and isinstance(b, str):
        return a.casefold() != b.casefold()
    return a != b


def other_listing_ids(features: pd.DataFrame, product_id: str) -> list[str]:
    """Ids of the listings of `product_id` in other shops. features: product_features columns."""
    row = features[features["product_id"] == product_id].iloc[0]
    others = features[(features["category"] == row["category"]) & (features["source"] != row["source"])]
    key = _name_key(row["name"])
    return [
        other["product_id"]
        for _, other in others.iterrows()
        if _name_key(other["name"]) == key
        and not any(_conflicts(row[c], other[c]) for c in ("energy_class", "capacity", "model_code"))
    ]
