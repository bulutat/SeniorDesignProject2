"""Candidate products, ratings and reviews from n11 (decision 24).

robots.txt (read 2026-12-17) allows category pages such as /beyaz-esya/camasir-makinesi with
"?pg=" and product pages (/urun/...); it disallows /rest/*, getProduct*, filters and tracking
parameters, which are never requested. Pages carry their data as JSON in `window.model = {...};`.

Category page: `searchResults[]` (20 per page) with groupId, title, brand, price,
totalReviewCount, categoryId, urlWithoutSellerShop; `totalCount`. One card per seller, so the same
product (groupId) can appear more than once. A page past the end answers 200 with no results.
The card has no 1-5 rating, only a satisfaction percentage, so rating_avg comes from the product
page.

Product page: `jsonLDProduct.aggregateRating` (ratingValue 1-5, ratingCount), three reviews in
`product.reviewsPickedWithAlgorithm` (score in percent: 100 = 5 stars; the rest load from
/rest/, which is disallowed) and seller-entered `product.productAttributes`. Names are never kept.
Checked on 2026-12-17: refrigerators 785 listings (40 pages), washing machines 361 (19 pages).
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable

import pandas as pd

from greenchoice.collect.appliances import appliance_category, listing_title
from greenchoice.collect.listing_pages import COLUMNS as LISTING_COLUMNS
from greenchoice.collect.model_codes import model_code_candidates

BASE = "https://www.n11.com"
MARKER = "window.model ="
COLUMNS = [*LISTING_COLUMNS, "energy_class"]
SKIP_KEYS = ("skipped_other_category", "skipped_not_appliance", "skipped_category_mismatch")
PRODUCT_URL = re.compile(r"^https://www\.n11\.com/urun/[^/?#]+-\d+$")
NEW_SCALE = re.compile(r"^([A-G])\s*\(\s*yeni enerji s[ıi]n[ıi]f[ıi]\s*\)$", re.IGNORECASE)
STAR_STEPS = {"20": 1, "40": 2, "60": 3, "80": 4, "100": 5}


def extract_model(html: str, name: str) -> dict:
    """The object after `window.model =`, read up to its matching brace (strings may hold braces)."""
    start = html.find("{", html.find(MARKER)) if MARKER in html else -1
    if start < 0:
        raise ValueError(f"{name}: sayfa verisi yok (sayfa engellenmiş veya değişmiş olabilir)")
    depth, in_string, escaped = 0, False, False
    for end in range(start, len(html)):
        ch = html[end]
        if in_string:
            escaped, in_string = (False, in_string) if escaped else (ch == "\\", ch != '"')
        elif ch == '"':
            in_string = True
        elif ch in "{}":
            depth += 1 if ch == "{" else -1
            if depth == 0:
                try:
                    return json.loads(html[start:end + 1])
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{name}: sayfa verisi okunamadı ({exc})") from exc
    raise ValueError(f"{name}: sayfa verisi yarım kalmış")


def targets(categories: dict[str, dict]) -> tuple[dict[str, str], dict[int, str]]:
    """config/categories.yaml -> ({category: path}, {n11 category id: category})."""
    paths, ids = {}, {}
    for category, spec in categories.items():
        shop = spec.get("n11")
        if not shop:
            continue
        path, cid = shop.get("listing_path"), shop.get("category_id")
        if not (isinstance(path, str) and path.startswith("/") and "?" not in path):
            raise ValueError(f"{category}: n11.listing_path düz bir kategori yolu olmalı; okunan {path!r}")
        if not isinstance(cid, int) or isinstance(cid, bool) or cid <= 0:
            raise ValueError(f"{category}: n11.category_id pozitif tam sayı olmalı; okunan {cid!r}")
        paths[category], ids[cid] = path, category
    return paths, ids


def page_url(path: str, page: int) -> str:
    return f"{BASE}{path}" if page == 1 else f"{BASE}{path}?pg={page}"


def _card(item: dict, category_ids: dict[int, str], where: str) -> tuple[dict | None, str | None]:
    group, title, price = item.get("groupId"), str(item.get("title") or "").strip(), item.get("price")
    path = item.get("urlWithoutSellerShop")
    if group is None or not title or not isinstance(path, str):
        raise ValueError(f"{where}: ürün numarası, adı veya adresi yok")
    if not isinstance(price, int | float) or price <= 0:
        raise ValueError(f"{where} ({title[:40]}): fiyat okunamadı: {price!r}")
    shop_category = category_ids.get(item.get("categoryId"))
    if shop_category is None:
        return None, "skipped_other_category"
    brand = str(item.get("brand") or "").strip()
    name = listing_title(brand, title)
    by_title = appliance_category(name, float(price))
    if by_title is None:
        return None, "skipped_not_appliance"
    if by_title != shop_category:
        return None, "skipped_category_mismatch"
    return {"product_id": f"n11-{int(group)}", "source": "n11", "url": BASE + path.split("?")[0],
            "category": shop_category, "brand_guess": brand or name.split()[0], "name": name,
            "price_tl": float(price), "rating_avg": None, "rating_count": int(item.get("totalReviewCount") or 0),
            "model_code_candidates": model_code_candidates(name), "source_file": where.split(": ")[0],
            "energy_class": None}, None


def parse_category_page(html: str, name: str, category_ids: dict[int, str]) -> tuple[list[dict], dict]:
    model = extract_model(html, name)
    cards = model.get("searchResults") or []
    report = {"total": model.get("totalCount"), "cards": len(cards), "products": 0,
              **dict.fromkeys(SKIP_KEYS, 0), "repeats_in_page": 0}
    rows: dict[str, dict] = {}
    for index, item in enumerate(cards, start=1):
        row, skipped = _card(item, category_ids, f"{name}: ürün {index}")
        if skipped:
            report[skipped] += 1
            continue
        known = rows.get(row["product_id"])
        if known:
            report["repeats_in_page"] += 1
            if row["rating_count"] <= known["rating_count"]:
                continue
        rows[row["product_id"]] = row
    report["products"] = len(rows)
    return list(rows.values()), report


def crawl_category(fetch: Callable[[str], str], path: str, category_ids: dict[int, str],
                   max_pages: int) -> tuple[pd.DataFrame, dict]:
    """Page 1, then every page its total announces (at most max_pages); stops at an empty page."""
    if max_pages < 1:
        raise ValueError("max_pages en az 1 olmalı")
    items, first = parse_category_page(fetch(page_url(path, 1)), page_url(path, 1), category_ids)
    if first["cards"] == 0:
        raise ValueError(f"{page_url(path, 1)}: ürün yok. Kategori adresi doğru mu? "
                         "config/categories.yaml -> n11.listing_path")
    announced = math.ceil((first["total"] or first["cards"]) / first["cards"])
    report = {**first, "pages_announced": announced, "pages_read": 1,
              "stopped_at_max_pages": announced > max_pages}
    for page in range(2, min(announced, max_pages) + 1):
        page_items, page_report = parse_category_page(fetch(page_url(path, page)), page_url(path, page),
                                                      category_ids)
        report["pages_read"] += 1
        for key in ("cards", *SKIP_KEYS, "repeats_in_page"):
            report[key] += page_report[key]
        if page_report["cards"] == 0:
            break
        items += page_items
    table = pd.DataFrame(items, columns=COLUMNS).sort_values("rating_count", ascending=False, kind="stable")
    before = len(table)
    table = table.drop_duplicates("product_id").reset_index(drop=True)
    table["model_code_candidates"] = table["model_code_candidates"].map(" | ".join)
    report.update(products=len(table), repeats_dropped=before - len(table))
    return table, report


def product_page_url(url: str) -> str:
    base = url.split("?")[0].split("#")[0].rstrip("/")
    if not PRODUCT_URL.match(base):
        raise ValueError(f"n11 ürün adresi değil: {url!r}")
    return base


def _date(text) -> str | None:
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", str(text or "").strip())
    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}" if match else None


def _review(entry: dict, product_id: str, where: str) -> dict:
    rating = STAR_STEPS.get(str(entry.get("score")).strip())
    if entry.get("id") is None or rating is None:
        raise ValueError(f"{where}: yorum numarası yok ya da puan beklenen adımda değil: {entry.get('score')!r}")
    return {"review_id": f"n11-{int(entry['id'])}", "product_id": product_id, "rating": rating,
            "text": " ".join(str(entry.get("contents") or "").split()), "date": _date(entry.get("createdDate")),
            "truncated": False, "site_aspects": None, "review_source": "n11_page"}


def parse_product_page(html: str, product_id: str, name: str) -> dict:
    """-> rating_avg, rating_count, energy_class (2021 scale, marked) and up to three reviews."""
    model = extract_model(html, name)
    product = model.get("product") or {}
    rating = (model.get("jsonLDProduct") or {}).get("aggregateRating") or {}
    count = int(rating.get("ratingCount") or 0)
    attrs = {str(a.get("key")): str(a.get("value") or "").strip() for a in product.get("productAttributes") or []
             if isinstance(a, dict)}  # [{"key": "Enerji Sınıfı", "seoName": ..., "value": ...}], seen 2026-12-17
    marked = NEW_SCALE.match(attrs.get("Enerji Sınıfı", ""))
    reviews = [_review(e, product_id, f"{name}: yorum {i}")
               for i, e in enumerate(product.get("reviewsPickedWithAlgorithm") or [], start=1)]
    return {"rating_avg": float(rating["ratingValue"]) if count and rating.get("ratingValue") else None,
            "rating_count": count, "energy_class": marked.group(1).upper() if marked else None,
            "reviews": [r for r in reviews if r["text"]]}


REVIEW_COLUMNS = ["review_id", "product_id", "rating", "text", "date", "truncated", "site_aspects",
                  "review_source"]


def fetch_reviews(fetch: Callable[[str], str], products: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """products: product_id and url columns. A page that cannot be read is reported per product."""
    rows, failed, read = [], {}, 0
    for product in products.to_dict("records"):
        try:
            url = product_page_url(product["url"])
            rows += parse_product_page(fetch(url), product["product_id"], url)["reviews"]
        except (ValueError, OSError) as exc:  # parse errors, robots.txt refusal, HTTP errors
            failed[product["product_id"]] = str(exc)
            continue
        read += 1
    table = pd.DataFrame(rows, columns=REVIEW_COLUMNS)
    return table, {"products_read": read, "reviews": len(table), "failed": failed}
