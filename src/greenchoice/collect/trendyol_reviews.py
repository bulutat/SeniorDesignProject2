"""Photo reviews from Trendyol review pages (decision 23).

The review service (apigw.trendyol.com) is disallowed by its robots.txt (checked again on
2026-12-17), so the full review list is never requested. The product's review page
(`.../-p-<id>/yorumlar`) is allowed and its HTML carries window["__review-detail__PROPS"]:
`productReviews` is null there, but `reviewImages.content` holds up to 30 photos of reviews.
One entry per photo, so a review with three photos appears three times: on the pages checked the
30 entries were 11-20 reviews. `reviewId` is the review and matches the comment-body number of
saved pages, so ids line up with `import-reviews`. Names (`userFullName`) are never kept.

Only reviews with photos: a selected sample. Every row says `review_source = photo` so the
report can count it apart from the reviews read from saved pages.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone

import pandas as pd

MARKER = 'window["__review-detail__PROPS"]='
ISTANBUL = timezone(timedelta(hours=3))  # Turkey keeps UTC+3 all year since 2016
PRODUCT_URL = re.compile(r"^https://www\.trendyol\.com/[^/?#]+/[^/?#]+-p-\d+$")
REVIEW_COLUMNS = ["review_id", "product_id", "rating", "text", "date", "truncated", "site_aspects",
                  "review_source"]


def review_page_url(product_url: str) -> str:
    base = product_url.split("?")[0].split("#")[0].rstrip("/")
    if not PRODUCT_URL.match(base):
        raise ValueError(f"Trendyol ürün adresi değil: {product_url!r}")
    return f"{base}/yorumlar"


def _props(html: str, name: str) -> dict:
    start = html.find(MARKER)
    if start < 0:
        raise ValueError(f"{name}: yorum verisi yok (sayfa engellenmiş veya değişmiş olabilir)")
    end = html.find("</script>", start)
    try:
        return json.loads(html[start + len(MARKER):end].strip().rstrip(";"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name}: yorum verisi okunamadı ({exc})") from exc


def _date(millis) -> str | None:
    if not isinstance(millis, int | float):
        return None
    return datetime.fromtimestamp(millis / 1000, tz=UTC).astimezone(ISTANBUL).date().isoformat()


def _row(entry: dict, product_id: str, where: str) -> dict:
    review_id, rate = entry.get("reviewId"), entry.get("rate")
    if review_id is None:
        raise ValueError(f"{where}: yorum numarası yok")
    if not isinstance(rate, int) or isinstance(rate, bool) or not 1 <= rate <= 5:
        raise ValueError(f"{where}: puan 1-5 arası bir tam sayı değil: {rate!r}")
    return {"review_id": f"ty-{int(review_id)}", "product_id": product_id, "rating": rate,
            "text": " ".join(str(entry.get("comment") or "").split()),
            "date": _date(entry.get("lastModifiedDate")), "truncated": False, "site_aspects": None,
            "review_source": "photo"}


def parse_review_page(html: str, product_id: str, name: str) -> tuple[list[dict], dict]:
    props = _props(html, name)
    images = props.get("reviewImages") or {}
    entries = images.get("content") or []
    rows: dict[str, dict] = {}
    skipped = 0
    for index, entry in enumerate(entries, start=1):
        row = _row(entry, product_id, f"{name}: yorum {index}")
        if not row["text"]:
            skipped += 1
            continue
        rows.setdefault(row["review_id"], row)
    rating = (props.get("product") or {}).get("ratingScore") or {}
    return list(rows.values()), {"comment_count": rating.get("commentCount"),
                                 "photos_total": images.get("totalElements"), "in_page": len(entries),
                                 "kept": len(rows), "skipped_no_text": skipped}


def fetch_reviews(fetch: Callable[[str], str], products: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """products: product_id and url columns. A page that cannot be read is reported per product."""
    rows, failed, read = [], {}, 0
    for product in products.to_dict("records"):
        try:
            url = review_page_url(product["url"])
            reviews, _ = parse_review_page(fetch(url), product["product_id"], url)
        except (ValueError, OSError) as exc:  # parse errors, robots.txt refusal, HTTP errors
            failed[product["product_id"]] = str(exc)
            continue
        read += 1
        rows += reviews
    table = pd.DataFrame(rows, columns=REVIEW_COLUMNS)
    return table, {"products_read": read, "reviews": len(table), "failed": failed}
