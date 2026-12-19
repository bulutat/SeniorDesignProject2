"""Text reviews embedded in Trendyol product pages, also for the same model sold elsewhere (decision 29).

The product page (allowed by robots.txt, read since decision 17b) carries up to 20 reviews in its
schema.org block: body, rating and date, with or without a photo (checked on 2026-12-19). The
author is in the same block and is never returned. There is no review number, so the id is a hash
of product, page, date and text (one page can serve two products of our list), and a text we already hold for the product is not added again.

Twins: a product from another shop (n11 shows only three reviews, decision 24) also gets the reviews
of Trendyol listings of the same model: same category, same brand and the same model key as in
collect/selection.py. Those rows say `review_source = twin_page`; the pairs are reported.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable

import pandas as pd

from greenchoice.collect.model_codes import model_code_candidates
from greenchoice.collect.selection import _brand, _key, _same
from greenchoice.collect.trendyol_product import _product_block
from greenchoice.collect.trendyol_reviews import REVIEW_COLUMNS
from greenchoice.preprocess.text import normalize_text

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_TWINS = 3
PAIR_COLUMNS = ["product_id", "name", "twin_id", "twin_name", "twin_url"]


def parse_page_reviews(html: str, product_id: str, page_id: str, source: str = "product_page") -> list[dict]:
    block = _product_block(html).get("review") or []
    rows = []
    for index, entry in enumerate(block if isinstance(block, list) else [block], start=1):
        text = " ".join(str(entry.get("reviewBody") or "").split())
        if not text:
            continue
        rating = (entry.get("reviewRating") or {}).get("ratingValue")
        if not isinstance(rating, int | float) or isinstance(rating, bool) or not 1 <= rating <= 5:
            raise ValueError(f"{page_id}: yorum {index}: puan 1-5 arası değil: {rating!r}")
        date = str(entry.get("datePublished") or "")
        digest = hashlib.sha1(f"{product_id}|{page_id}|{date}|{text}".encode()).hexdigest()[:16]
        rows.append({"review_id": f"typ-{digest}", "product_id": product_id, "rating": int(rating),
                     "text": text, "date": date if DATE.match(date) else None, "truncated": False,
                     "site_aspects": None, "review_source": source})
    return rows


def _model_key(name: str, code, product_id: str) -> str:
    codes = [code.strip()] if isinstance(code, str) and code.strip() else model_code_candidates(name)
    return _key(codes, product_id, name)


def find_twins(products: pd.DataFrame, crawled: pd.DataFrame) -> pd.DataFrame:
    """Trendyol listings (crawl-trendyol) of the same model, most rated first, at most MAX_TWINS."""
    listings = [{**r, "key": _model_key(r["name"], None, r["product_id"]),
                 "brand": _brand(str(r["brand_guess"]), r["name"])}
                for r in crawled.sort_values("rating_count", ascending=False, kind="stable").to_dict("records")]
    pairs = []
    for product in products[products["source"] != "trendyol"].to_dict("records"):
        key = _model_key(product["name"], product.get("model_code"), product["product_id"])
        brand = _brand(str(product.get("brand") or ""), product["name"])
        same = [r for r in listings if r["category"] == product["category"] and r["brand"] == brand
                and r["rating_count"] > 0 and _same(key, r["key"])]
        pairs += [{"product_id": product["product_id"], "name": product["name"], "twin_id": r["product_id"],
                   "twin_name": r["name"], "twin_url": r["url"]} for r in same[:MAX_TWINS]]
    return pd.DataFrame(pairs, columns=PAIR_COLUMNS)


def fetch_page_reviews(fetch: Callable[[str], str], products: pd.DataFrame, pairs: pd.DataFrame,
                       old: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """-> (reviews not held yet, report). A page that cannot be read is reported, never hidden."""
    own = products[products["source"] == "trendyol"]
    jobs = [(p, p, u, "product_page") for p, u in zip(own["product_id"], own["url"], strict=True)]
    jobs += [(p, t, u, "twin_page") for p, t, u in
             zip(pairs["product_id"], pairs["twin_id"], pairs["twin_url"], strict=True)]
    held = {(p, normalize_text(str(t))) for p, t in zip(old["product_id"], old["text"], strict=True)}
    rows, failed, found = [], {}, 0
    for product_id, page_id, url, source in jobs:
        try:
            reviews = parse_page_reviews(fetch(url), product_id, page_id, source)
        except (ValueError, OSError) as exc:  # parse errors, robots.txt refusal, HTTP errors
            failed[page_id] = str(exc)
            continue
        found += len(reviews)
        for row in reviews:
            text = (product_id, normalize_text(row["text"]))
            if text not in held:
                held.add(text)
                rows.append(row)
    table = pd.DataFrame(rows, columns=REVIEW_COLUMNS)
    return table, {"pages": len(jobs), "read": len(jobs) - len(failed), "reviews_in_pages": found,
                   "new": len(table), "new_by_source": table["review_source"].value_counts().to_dict(),
                   "products_with_twins": int(pairs["product_id"].nunique()), "failed": failed}
