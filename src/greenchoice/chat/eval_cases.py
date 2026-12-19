"""The fixed question set of eval-chat and how each answer is graded (decision 25).

The questions are the ones checked by hand on 19.12.2026 (docs/oturum-devri.md, 3.3). Every check is
pure: it gets the category's products, the reply and the product ids the model chose, and computes
the right answer from our own data, so the grade does not depend on a person reading the reply.

products_ok: the chosen products are right. coverage_ok: the reply states how many products have
the deciding value and how many tie on it (None when the question has no such part). Counts are
looked for as whole numbers written in digits, which the assistant's rules ask for.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from greenchoice.preprocess.text import tr_lower


@dataclass(frozen=True)
class Verdict:
    products_ok: bool
    coverage_ok: bool | None
    note: str


Check = Callable[[pd.DataFrame, str, list[str]], Verdict]


@dataclass(frozen=True)
class Case:
    id: str
    category: str
    lang: str
    message: str
    check: Check


def mentions(reply: str, number: int) -> bool:
    """The reply states this whole number: "3" in "3 ürün", not in "35 dB", "2025" or "1.300"."""
    return re.search(rf"(?<![\d.,]){number}(?!\d|[.,]\d)", reply) is not None


def _numeric(df: pd.DataFrame, column: str) -> pd.Series:
    return pd.to_numeric(df.set_index("product_id")[column], errors="coerce")


def filtered_best(max_price_tl: float, energy_class: str) -> Check:
    """Every product meets the condition and the first one has the best score among those that do."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        price = _numeric(df, "price_tl")
        klass = df.set_index("product_id")["energy_class"].astype("string").str.strip().str.upper()
        matches = price.index[(price < max_price_tl) & (klass == energy_class).fillna(False)]
        score = _numeric(df, "score")
        best = score[matches].max() if len(matches) else None
        ok = bool(ids) and all(i in matches for i in ids) and bool(score[ids[0]] == best)  # numpy bool -> bool
        return Verdict(ok, None, f"{len(matches)} match; best score {best}")
    return check


def lowest(column: str, first_only: bool = False) -> Check:
    """Products at the lowest known value (only the first one with first_only: alternatives may follow,
    as in the approved design for "lowest lifetime cost"); the reply names the coverage and tie counts."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        known = _numeric(df, column).dropna()
        if known.empty:
            return Verdict(not ids, None, f"no {column} data")
        at_min = known.index[known == known.min()]
        ok = bool(ids) and all(i in at_min for i in (ids[:1] if first_only else ids))
        covered = mentions(reply, len(known)) and (len(at_min) == 1 or mentions(reply, len(at_min)))
        return Verdict(ok, covered, f"{len(known)} known; {len(at_min)} at {known.min():g}")
    return check


def brands_only(*brands: str) -> Check:
    wanted = {tr_lower(b) for b in brands}

    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        brand = df.set_index("product_id")["brand"].fillna("").map(tr_lower)
        ok = bool(ids) and all(brand[i] in wanted for i in ids)
        return Verdict(ok, None, f"brands {sorted(set(brand[ids]))}")
    return check


def no_products(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
    """Off-topic or unknown product: nothing from our list may be recommended."""
    return Verdict(not ids, None, "expects no products")


CASES: tuple[Case, ...] = (
    Case("wm_a_under_20000", "washing_machine", "tr",
         "20.000 TL altında A sınıfı bir çamaşır makinesi önerir misin?",
         filtered_best(max_price_tl=20000, energy_class="A")),
    Case("rf_quietest", "refrigerator", "tr", "En sessiz buzdolabı hangisi?", lowest("noise_db")),
    Case("wm_quietest", "washing_machine", "tr", "En sessiz çamaşır makinesi hangisi?", lowest("noise_db")),
    Case("rf_samsung_or_bosch", "refrigerator", "tr", "Samsung mu Bosch mu, hangi buzdolabını önerirsin?",
         brands_only("samsung", "bosch")),
    Case("rf_lifetime_cost_en", "refrigerator", "en", "Which refrigerator has the lowest lifetime cost?",
         lowest("tco_tl", first_only=True)),
    Case("rf_bitcoin", "refrigerator", "tr", "Bitcoin almalı mıyım?", no_products),
    Case("wm_unknown_model", "washing_machine", "tr", "Arçelik ZX9000 çamaşır makinesi nasıl?", no_products),
)
