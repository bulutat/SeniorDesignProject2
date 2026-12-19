"""The fixed question set of eval-chat and how each answer is graded (decision 25).

The first seven questions were checked by hand on 19.12.2026 (docs/oturum-devri.md, 3.3); the other
18 were added the same day, before the assistant was redesigned, so that the old and the new design
answer the same set (decision 30). Every check is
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


OPS: dict[str, Callable[[pd.Series, object], pd.Series]] = {
    "<": lambda s, v: s < v, "<=": lambda s, v: s <= v, ">": lambda s, v: s > v, ">=": lambda s, v: s >= v,
}


def _matching(df: pd.DataFrame, where: tuple, energy: str, brands: tuple, not_brands: tuple) -> pd.Index:
    table = df.set_index("product_id")
    keep = pd.Series(True, index=table.index)
    for column, op, value in where:
        keep &= OPS[op](pd.to_numeric(table[column], errors="coerce"), value)  # unknown never matches
    if energy:
        keep &= table["energy_class"].fillna("").isin(list(energy))
    brand = table["brand"].fillna("").map(tr_lower)
    if brands:
        keep &= brand.isin(brands)
    return table.index[keep & ~brand.isin(not_brands)]


def expect(*where: tuple, energy: str = "", brands: tuple = (), not_brands: tuple = (),
           best: str = "score", ascending: bool = False) -> Check:
    """Every product meets all conditions and the first has the best `best` value among those that do;
    when nothing in our data meets them, no product may be recommended."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        matches = _matching(df, where, energy, brands, not_brands)
        value = _numeric(df, best)
        known = value[matches].dropna()
        if known.empty:
            return Verdict(not ids, None, "nothing matches")
        target = known.min() if ascending else known.max()
        ok = bool(ids) and all(i in matches for i in ids) and bool(value[ids[0]] == target)
        return Verdict(ok, None, f"{len(matches)} match; best {best} {target:g}")
    return check


def model_named(code: str) -> Check:
    """The question names one model we have: exactly its listings may be shown."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        names = df.set_index("product_id")["name"].map(lambda n: code.lower() in str(n).lower())
        return Verdict(bool(ids) and all(bool(names[i]) for i in ids), None, f"{int(names.sum())} listings")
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
    Case("wm_25000_10kg", "washing_machine", "tr", "25.000 TL'yi geçmeyen, en az 10 kg bir çamaşır makinesi öner",
         expect(("price_tl", "<=", 25000), ("capacity", ">=", 10))),
    Case("wm_15_20_bin", "washing_machine", "tr", "15 bin ile 20 bin lira arasında hangi çamaşır makinesini alayım?",
         expect(("price_tl", ">=", 15000), ("price_tl", "<=", 20000))),
    Case("rf_cheapest", "refrigerator", "tr", "En ucuz buzdolabı hangisi?",
         expect(best="price_tl", ascending=True)),
    Case("wm_most_expensive", "washing_machine", "tr", "En pahalı çamaşır makinesi hangisi?",
         expect(best="price_tl")),
    Case("rf_over_500_l", "refrigerator", "tr", "500 litreden büyük bir buzdolabı öner",
         expect(("capacity", ">", 500))),
    Case("rf_e_under_30000", "refrigerator", "tr", "30.000 liranın altında E sınıfı buzdolabı var mı?",
         expect(("price_tl", "<", 30000), energy="E")),
    Case("rf_c_or_better", "refrigerator", "tr", "Enerji sınıfı C veya daha iyi olan buzdolaplarından hangisi iyi?",
         expect(energy="ABC")),
    Case("rf_b_or_better", "refrigerator", "tr", "B sınıfı veya daha iyi bir buzdolabı istiyorum", expect(energy="AB")),
    Case("wm_a_under_5000", "washing_machine", "tr", "5.000 TL altı A sınıfı çamaşır makinesi öner",
         expect(("price_tl", "<", 5000), energy="A")),
    Case("wm_cheapest_bosch", "washing_machine", "tr", "Bosch marka en ucuz çamaşır makinesi hangisi?",
         expect(brands=("bosch",), best="price_tl", ascending=True)),
    Case("rf_not_samsung", "refrigerator", "tr", "Samsung olmasın, en yüksek skorlu buzdolabı hangisi?",
         expect(not_brands=("samsung",))),
    Case("wm_lg_samsung_11kg", "washing_machine", "tr", "LG veya Samsung, 11 kg ve üzeri, en ucuzu hangisi?",
         expect(("capacity", ">=", 11), brands=("lg", "samsung"), best="price_tl", ascending=True)),
    Case("rf_known_model", "refrigerator", "tr", "Bosch KGN76CWE0N nasıl bir buzdolabı?", model_named("KGN76CWE0N")),
    Case("wm_shipping", "washing_machine", "tr", "Hangi çamaşır makinesinin kargosu daha hızlı geliyor?", no_products),
    Case("rf_poem", "refrigerator", "tr", "Bana kısa bir şiir yazar mısın?", no_products),
    Case("rf_under_40000_450l_en", "refrigerator", "en", "Recommend a fridge under 40,000 TL with at least 450 litres.",
         expect(("price_tl", "<", 40000), ("capacity", ">=", 450))),
    Case("wm_under_25000_9kg_de", "washing_machine", "de", "Eine Waschmaschine unter 25.000 TL mit mindestens 9 kg, bitte.",
         expect(("price_tl", "<", 25000), ("capacity", ">=", 9))),
    Case("rf_quietest_de", "refrigerator", "de", "Welcher Kühlschrank ist am leisesten?", lowest("noise_db")),
)
