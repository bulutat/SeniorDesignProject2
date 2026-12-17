"""Candidate products from Trendyol category pages (decision 21).

robots.txt (read 2026-12-17) allows plain category pages such as /camasir-makinesi-x-c103625 and
their "?pi=" pages for every user agent. Search (/sr, ?q=), sorting (?sst=) and filters stay
disallowed and are never requested; PoliteClient checks every address anyway.

The server-rendered HTML carries the listing as JSON in window["__single-search-result__PROPS"]:
data.products[] with id, name, brand, category {id, name}, price.current,
ratingScore {averageRating, totalCount} and productCardAttributes (energy class), plus data.total.
Checked on 2026-12-17 on both categories: 36 products per page, a page past the end answers 404,
and a wrong category address answers 200 with pageType "no_result" and no products.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable

import pandas as pd

from greenchoice.collect.appliances import appliance_category
from greenchoice.collect.listing_pages import COLUMNS as LISTING_COLUMNS
from greenchoice.collect.model_codes import model_code_candidates
from greenchoice.preprocess.energy_labels import class_from_title
from greenchoice.preprocess.text import tr_lower

BASE = "https://www.trendyol.com"
MARKER = 'window["__single-search-result__PROPS"]='
# "E (Yeni Enerji Sınıfı)" is marked as the 2021 scale. A bare letter only counts when the card also
# says "Enerji Sınıf Aralığı: A'dan G'ye", because the old scale (A+++ ... D) used bare letters too.
NEW_SCALE_NOTE = re.compile(r"^([A-G])\s*\(yeni enerji s[ıi]n[ıi]f[ıi]\)$", re.IGNORECASE)
BARE_CLASS = re.compile(r"^[A-G]$")
A_TO_G = "A'dan G'ye"
ENERGY_KEYS = ("energy_class_old_scale", "energy_class_unclear", "energy_class_conflict")
COLUMNS = [*LISTING_COLUMNS, "energy_class"]  # import-listings columns, so select-candidates reads it
SKIP_KEYS = ("skipped_other_category", "skipped_not_appliance", "skipped_category_mismatch")


def targets(categories: dict[str, dict]) -> tuple[dict[str, str], dict[int, str]]:
    """config/categories.yaml -> ({category: listing path}, {Trendyol category id: category}).
    Only a plain category path is accepted: a query string could carry a disallowed parameter."""
    paths, ids = {}, {}
    for category, spec in categories.items():
        shop = spec.get("trendyol")
        if not shop:
            continue
        path, cid = shop.get("listing_path"), shop.get("category_id")
        if not (isinstance(path, str) and path.startswith("/") and "-x-c" in path and "?" not in path):
            raise ValueError(f"{category}: trendyol.listing_path düz bir kategori yolu olmalı, ör. "
                             f"'/buzdolabi-x-c103623'; okunan {path!r}")
        if not isinstance(cid, int) or isinstance(cid, bool) or cid <= 0:
            raise ValueError(f"{category}: trendyol.category_id pozitif tam sayı olmalı; okunan {cid!r}")
        paths[category], ids[cid] = path, category
    return paths, ids


def page_url(path: str, page: int) -> str:
    return f"{BASE}{path}" if page == 1 else f"{BASE}{path}?pi={page}"


def _props(html: str, name: str) -> dict:
    start = html.find(MARKER)
    if start < 0:
        raise ValueError(f"{name}: ürün listesi verisi yok (sayfa engellenmiş veya değişmiş olabilir)")
    end = html.find("</script>", start)
    try:
        return json.loads(html[start + len(MARKER):end].strip().rstrip(";"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name}: ürün listesi verisi okunamadı ({exc})") from exc


def _energy_class(item: dict, title: str) -> tuple[str | None, str | None]:
    """(2021 class, None) or (None, the report key that says why it is not used)."""
    attrs = {a.get("attributeName"): str(a.get("attributeValueName") or "").strip()
             for a in (item.get("productCardAttributes") or {}).get("attributes") or []}
    value = attrs.get("Enerji Sınıfı")
    if not value:
        return None, None
    noted = NEW_SCALE_NOTE.match(value)
    if noted:
        cls = noted.group(1).upper()
    elif BARE_CLASS.match(value.upper()):
        if attrs.get("Enerji Sınıf Aralığı") != A_TO_G:
            return None, "energy_class_unclear"
        cls = value.upper()
    else:
        return None, "energy_class_old_scale"  # "A+++", "A++" ...
    in_title = class_from_title(title)
    if in_title and in_title != cls:  # seller data disagrees with itself: trust neither
        return None, "energy_class_conflict"
    return cls, None


def _title(brand: str, name: str) -> str:
    return name if not brand or tr_lower(name).startswith(tr_lower(brand)) else f"{brand} {name}"


def _required(item: dict, where: str) -> tuple[int, str, float, str]:
    pid, name, url = item.get("id"), str(item.get("name") or "").strip(), item.get("url")
    price = (item.get("price") or {}).get("current")
    if pid is None or not name or not isinstance(url, str):
        raise ValueError(f"{where}: ürün numarası, adı veya adresi yok")
    if not isinstance(price, int | float) or price <= 0:
        raise ValueError(f"{where} ({name[:40]}): fiyat okunamadı: {price!r}")
    return int(pid), name, float(price), url


def _parse_item(item: dict, category_ids: dict[int, str], where: str) -> tuple[dict | None, str | None]:
    """(row, energy note or None) or (None, the report key that counts why it was skipped)."""
    pid, name, price, url = _required(item, where)
    shop_category = category_ids.get((item.get("category") or {}).get("id"))
    if shop_category is None:
        return None, "skipped_other_category"
    brand = str(item.get("brand") or "").strip()
    title = _title(brand, name)
    by_title = appliance_category(title, price)
    if by_title is None:
        return None, "skipped_not_appliance"
    if by_title != shop_category:
        return None, "skipped_category_mismatch"
    rating = item.get("ratingScore") or {}
    count = int(rating.get("totalCount") or 0)
    energy, energy_note = _energy_class(item, title)
    return {
        "product_id": f"ty-{pid}", "source": "trendyol", "url": BASE + url.split("?")[0],
        "category": shop_category, "brand_guess": brand or title.split()[0], "name": title,
        "price_tl": price, "rating_avg": float(rating["averageRating"]) if count else None,
        "rating_count": count, "model_code_candidates": model_code_candidates(title),
        "source_file": where.split(": ")[0], "energy_class": energy,
    }, energy_note


def parse_category_page(html: str, name: str, category_ids: dict[int, str]) -> tuple[list[dict], dict]:
    """One category page -> candidate rows. category_ids maps Trendyol category ids to ours."""
    props = _props(html, name)
    data = props.get("data") or {}
    products = data.get("products") or []
    report = {"page_type": ((props.get("context") or {}).get("pageConfig") or {}).get("pageType"),
              "total": data.get("total"), "cards": len(products), "products": 0,
              **dict.fromkeys(SKIP_KEYS, 0), **dict.fromkeys(ENERGY_KEYS, 0)}
    items = []
    for index, item in enumerate(products, start=1):
        row, note = _parse_item(item, category_ids, f"{name}: ürün {index}")
        if note:
            report[note] += 1
        if row is not None:
            items.append(row)
    report["products"] = len(items)
    return items, report


def _is_not_found(exc: Exception) -> bool:
    return getattr(getattr(exc, "response", None), "status_code", None) == 404


def crawl_category(fetch: Callable[[str], str], path: str, category_ids: dict[int, str],
                   max_pages: int) -> tuple[pd.DataFrame, dict]:
    """Reads page 1, then every page its total announces (at most max_pages). fetch is
    PoliteClient.get_text in use and a fake in tests."""
    if max_pages < 1:
        raise ValueError("max_pages en az 1 olmalı")
    items, first = parse_category_page(fetch(page_url(path, 1)), page_url(path, 1), category_ids)
    if first["cards"] == 0:
        raise ValueError(f"{page_url(path, 1)}: ürün yok (sayfa türü {first['page_type']!r}). "
                         "Kategori adresi doğru mu? config/categories.yaml -> trendyol.listing_path")
    announced = math.ceil((first["total"] or first["cards"]) / first["cards"])
    report = {**first, "pages_announced": announced, "pages_read": 1, "ended_early": None,
              "stopped_at_max_pages": announced > max_pages}
    for page in range(2, min(announced, max_pages) + 1):
        url = page_url(path, page)
        try:
            html = fetch(url)
        except OSError as exc:  # the listing shrank since page 1: the real site answers 404
            if not _is_not_found(exc):
                raise
            report["ended_early"] = url
            break
        page_items, page_report = parse_category_page(html, url, category_ids)
        items += page_items
        report["pages_read"] += 1
        for key in ("cards", *SKIP_KEYS, *ENERGY_KEYS):
            report[key] += page_report[key]
        if page_report["cards"] == 0:
            break
    table = pd.DataFrame(items, columns=COLUMNS)
    before = len(table)
    table = table.drop_duplicates("product_id").reset_index(drop=True)
    table["model_code_candidates"] = table["model_code_candidates"].map(" | ".join)
    report.update(products=len(table), repeats_dropped=before - len(table))
    return table, report
