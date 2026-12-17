"""Chosen candidates -> new rows of the product list (decision 22).

select-candidates picks the products; this turns them into the columns of the pilot list
(contracts.PRODUCT_COLUMNS plus `model_code_source`). Model codes are not typed by a person any
more: when the title names exactly one code it is taken and marked `title`; with no code the field
stays empty; with two different codes it stays empty and the product goes to a short review list.
The energy class comes from the category page (collect/trendyol_listing.py). Each product page can
fill what is still empty: capacity and warranty (Trendyol), the 1-5 rating and the marked 2021
energy class (n11, decision 24). A page that cannot be read is reported, never hidden.
"""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd

ROW_COLUMNS = ["product_id", "source", "url", "category", "brand", "model_code", "model_code_source",
               "name", "price_tl", "energy_class", "capacity", "warranty_years", "rating_avg",
               "rating_count"]
REVIEW_COLUMNS = ["product_id", "category", "name", "url", "candidates", "model_code"]
Details = Callable[[str, str], dict]  # (url, category) -> any of DETAIL_FIELDS
DETAIL_FIELDS = ("capacity", "warranty_years", "rating_avg", "rating_count", "energy_class")


def _unique_codes(codes) -> list[str]:
    if not isinstance(codes, str):
        return []
    seen: dict[str, str] = {}
    for code in (c.strip() for c in codes.split("|")):
        if code:
            seen.setdefault(code.upper(), code)
    return list(seen.values())


def model_code_from_title(codes) -> tuple[str | None, str | None]:
    """(code, "title") when the title names exactly one code, else (None, None)."""
    unique = _unique_codes(codes)
    return (unique[0], "title") if len(unique) == 1 else (None, None)


def _read_details(rows: pd.DataFrame, details: Details) -> dict:
    failed = {}
    for index, row in rows.iterrows():
        try:
            facts = details(row["url"], row["category"])
        except (ValueError, OSError) as exc:  # parse errors, robots.txt refusal, HTTP errors
            failed[row["product_id"]] = str(exc)
            continue
        for field in DETAIL_FIELDS:  # a value the category page already gave is kept
            if facts.get(field) is not None and pd.isna(rows.at[index, field]):
                rows.at[index, field] = facts[field]
    return {"read": len(rows) - len(failed), "failed": failed}


def candidate_rows(chosen: pd.DataFrame, crawled: pd.DataFrame | None = None,
                   details: Details | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """-> (product rows, model codes for a person to check, report)."""
    energy = {}
    if crawled is not None:
        known = crawled.dropna(subset=["energy_class"])
        energy = dict(zip(known["product_id"], known["energy_class"], strict=True))
    rows, review, counts = [], [], {"title": 0, "none": 0, "needs_review": 0}
    for item in chosen.to_dict("records"):
        code, code_source = model_code_from_title(item.get("model_codes"))
        unique = _unique_codes(item.get("model_codes"))
        counts["title" if code else "needs_review" if len(unique) > 1 else "none"] += 1
        if len(unique) > 1:
            review.append({"product_id": item["product_id"], "category": item["category"],
                           "name": item["name"], "url": item["url"], "candidates": " | ".join(unique),
                           "model_code": ""})
        rows.append({**{c: item.get(c) for c in ROW_COLUMNS}, "model_code": code,
                     "model_code_source": code_source, "energy_class": energy.get(item["product_id"]),
                     "capacity": None, "warranty_years": None})
    table = pd.DataFrame(rows, columns=ROW_COLUMNS)
    report = {"model_code": counts, "energy_class_from_listing": int(table["energy_class"].notna().sum())}
    if details is not None:
        report["details"] = _read_details(table, details)
    return table, pd.DataFrame(review, columns=REVIEW_COLUMNS), report
