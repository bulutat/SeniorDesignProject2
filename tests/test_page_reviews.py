"""Reviews inside Trendyol product pages and same-model listings. Reviews and products are invented."""

import json

import pandas as pd
import pytest

from greenchoice.collect.page_reviews import fetch_page_reviews, find_twins, parse_page_reviews
from greenchoice.pipeline import add_page_reviews


def page(*reviews):
    block = {"@type": "Product", "name": "X", "review": [
        {"@type": "Review", "author": {"name": "Gizli Kişi"}, "datePublished": "2026-10-05",
         "reviewBody": text, "reviewRating": {"ratingValue": rating}} for text, rating in reviews]}
    return f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>'


PRODUCTS = pd.DataFrame([
    {"product_id": "ty-1", "source": "trendyol", "category": "washing_machine", "brand": "Beko",
     "model_code": None, "name": "Beko CM 10120 10 Kg Çamaşır Makinesi", "url": "u/ty-1"},
    {"product_id": "n11-2", "source": "n11", "category": "washing_machine", "brand": "Profilo",
     "model_code": "CGA252Z0TR", "name": "Profilo CGA252Z0TR 10 KG Çamaşır Makinesi", "url": "u/n11-2"},
    {"product_id": "n11-3", "source": "n11", "category": "washing_machine", "brand": "Altus",
     "model_code": None, "name": "Altus AL 9103 D 1000 Devir 9 KG Çamaşır Makinesi", "url": "u/n11-3"},
])
CRAWLED = pd.DataFrame([
    {"product_id": i, "category": c, "brand_guess": b, "name": n, "url": f"u/{i}", "rating_count": k}
    for i, c, b, n, k in [
        ("ty-20", "washing_machine", "Profilo", "Profilo CGA252Z0TR 10 kg 1200 Devir", 40),
        ("ty-21", "washing_machine", "Profilo", "Profilo CGA252X0TR 10 kg 1200 Devir", 90),
        ("ty-22", "refrigerator", "Profilo", "Profilo CGA252Z0TR Buzdolabı", 50),
        ("ty-30", "washing_machine", "Altus", "Altus AL 9103 D 9 kg Çamaşır Makinesi", 12),
        ("ty-31", "washing_machine", "Altus", "Altus AL 9103 DB 9 kg Çamaşır Makinesi", 80),
        ("ty-32", "washing_machine", "Altus", "Altus AL 9103 D 9 kg Çamaşır Makinesi", 0)]])
OLD = pd.DataFrame([{"review_id": "ty-9", "product_id": "ty-1", "rating": "5", "text": "Çok  sessiz çalışıyor",
                     "review_source": "photo"}])


def test_text_rating_and_date_are_read_but_never_the_author():
    rows = parse_page_reviews(page(("Üç ayda bozuldu", 1), ("", 5)), "ty-1", "ty-1")
    assert len(rows) == 1 and "Gizli" not in str(rows)
    assert (rows[0]["text"], rows[0]["rating"], rows[0]["date"]) == ("Üç ayda bozuldu", 1, "2026-10-05")
    assert rows[0]["review_source"] == "product_page"
    assert rows == parse_page_reviews(page(("Üç ayda bozuldu", 1)), "ty-1", "ty-1")  # stable ids


def test_one_page_used_for_two_products_gives_different_ids():
    """Cleaning drops a repeated review_id, so the second product would lose its reviews."""
    first, second = (parse_page_reviews(page(("iyi ürün", 5)), p, "ty-20", "twin_page") for p in ("hb-1", "n11-2"))
    assert first[0]["review_id"] != second[0]["review_id"]


def test_a_rating_outside_the_scale_is_an_error():
    with pytest.raises(ValueError, match="puan"):
        parse_page_reviews(page(("iyi", 9)), "ty-1", "ty-1")


def test_twins_need_the_same_model_brand_and_category():
    pairs = find_twins(PRODUCTS, CRAWLED)
    assert pairs[["product_id", "twin_id"]].values.tolist() == [["n11-2", "ty-20"], ["n11-3", "ty-30"]]


def test_known_texts_are_not_added_again_and_failures_are_reported():
    pages = {"u/ty-1": page(("Çok sessiz çalışıyor", 5), ("Servis geç geldi", 2)),
             "u/ty-20": page(("Elektrik faturası düştü", 5))}

    def fetch(url):
        if url not in pages:
            raise PermissionError("izin yok")
        return pages[url]

    table, report = fetch_page_reviews(fetch, PRODUCTS, find_twins(PRODUCTS, CRAWLED), OLD)
    assert table[["product_id", "text", "review_source"]].values.tolist() == [
        ["ty-1", "Servis geç geldi", "product_page"], ["n11-2", "Elektrik faturası düştü", "twin_page"]]
    assert report["read"] == 2 and list(report["failed"]) == ["ty-30"]


def test_command_keeps_the_old_file_and_every_old_review(tmp_path):
    products, crawled, reviews = (tmp_path / n for n in ("p.csv", "c.csv", "reviews.csv"))
    PRODUCTS.to_csv(products, index=False)
    CRAWLED.to_csv(crawled, index=False)
    OLD.to_csv(reviews, index=False)

    class Client:
        def get_text(self, url):
            return page((f"Yorum {url}", 4))

    report = add_page_reviews(products, crawled, reviews, client=Client())
    after = pd.read_csv(reviews, dtype=str)
    assert after["review_id"].iloc[0] == "ty-9" and len(after) == 4 == report["total_reviews"]
    assert len(pd.read_csv(report["backup"])) == 1
    again = add_page_reviews(products, crawled, reviews, client=Client())
    assert again["new"] == 0 and again["backup"] != report["backup"]  # a second run keeps the first copy
