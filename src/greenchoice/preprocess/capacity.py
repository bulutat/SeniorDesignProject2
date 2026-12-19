"""Capacity (litres for refrigerators, kg for washing machines) from the store's product title.

Trendyol's property table often gives a range ("11 - 13 L", "501-525 L"), so it cannot tell the
real capacity; the title usually states it exactly ("... 8 kg ..."). Order of trust, written to
`capacity_source`: `title` (exact value), then `data` (the collected product data or the
manufacturer's label, preprocess/energy_labels.py).
A value that neither gives stays empty. Nothing is estimated from a range.
"""

from __future__ import annotations

import re

import pandas as pd

# Unit and plausible limits per category; outside the limits the number is not a capacity.
_NUMBER = r"(?<![\w.,/-])(\d{1,4}(?:[.,]\d)?)"
_RULES = {
    "refrigerator": (re.compile(_NUMBER + r"\s*(?:litre|lt|l)(?!\w)", re.IGNORECASE), 30, 1000),
    # "10/6 kg" is washing/drying: the first number is the washing capacity
    "washing_machine": (re.compile(_NUMBER + r"(?:\s*/\s*\d{1,2})?\s*kg(?!\w)", re.IGNORECASE), 2, 25),
}


def capacity_from_title(name, category: str) -> float | None:
    """Largest plausible value: a title may also name the freezer part or the drying load."""
    if not isinstance(name, str) or category not in _RULES:
        return None
    pattern, low, high = _RULES[category]
    values = [float(v.replace(",", ".")) for v in pattern.findall(name)]
    return max((v for v in values if low <= v <= high), default=None)


def apply_title_capacity(products: pd.DataFrame) -> pd.DataFrame:
    out = products.copy()
    title = pd.Series([capacity_from_title(n if pd.notna(n) else None, c)
                       for n, c in zip(out["name"], out["category"], strict=True)],
                      index=out.index, dtype=float)
    shop = pd.to_numeric(out["capacity"], errors="coerce")
    out["capacity"] = title.fillna(shop)
    source = pd.Series(pd.NA, index=out.index, dtype="object")
    source[shop.notna()] = "data"
    source[title.notna()] = "title"
    out["capacity_source"] = source
    return out
