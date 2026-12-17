"""Photo reviews from Trendyol review pages. Synthetic pages with the structure seen on the real
site on 2026-12-17 (docs/kaynak-inceleme.md); no network, no real review text or names."""

import json

import pandas as pd
import pytest

from greenchoice.collect.trendyol_reviews import fetch_reviews, parse_review_page, review_page_url

# 2026-12-17 12:00 in Istanbul (UTC+3) is 09:00 UTC
NOON_17_DEC = 1797498000000


def item(review_id, rate=5, comment="Sessiz çalışıyor, çok memnunuz.", media_id=None, when=NOON_17_DEC):
    return {"id": media_id or review_id + 1, "reviewId": review_id, "rate": rate, "comment": comment,
            "userFullName": "A** B**", "sellerName": "Satıcı", "trusted": True,
            "mediaFile": [{"url": "https://cdn.example/x.jpg"}], "lastModifiedDate": when}


def html(content, comment_count=59, total=None):
    props = {"product": {"ratingScore": {"averageRating": 4.5, "commentCount": comment_count, "totalCount": 130}},
             "productReviews": None,
             "reviewImages": {"content": content, "totalElements": len(content) if total is None else total,
                              "totalPages": 1}}
    return f'<html><script>window["__review-detail__PROPS"]={json.dumps(props)}</script></html>'


def test_reads_text_rating_and_date_and_keeps_no_names():
    reviews, report = parse_review_page(html([item(613147695, rate=4)]), "ty-1", "p")
    assert reviews == [{"review_id": "ty-613147695", "product_id": "ty-1", "rating": 4,
                        "text": "Sessiz çalışıyor, çok memnunuz.", "date": "2026-12-17", "truncated": False,
                        "site_aspects": None, "review_source": "photo"}]
    assert "A** B**" not in json.dumps(reviews)
    assert report == {"comment_count": 59, "photos_total": 1, "in_page": 1, "kept": 1, "skipped_no_text": 0}


def test_a_review_with_two_photos_is_one_review():
    page = html([item(651959116, media_id=140855532), item(651959116, media_id=140855530)])
    reviews, report = parse_review_page(page, "ty-1", "p")
    assert [r["review_id"] for r in reviews] == ["ty-651959116"] and report["in_page"] == 2


def test_photo_only_reviews_and_extra_spaces():
    page = html([item(1, comment="   "), item(2, comment="  Çok   iyi\n ürün  ")])
    reviews, report = parse_review_page(page, "ty-1", "p")
    assert [r["text"] for r in reviews] == ["Çok iyi ürün"] and report["skipped_no_text"] == 1


def test_page_without_review_data_fails_with_its_name():
    with pytest.raises(ValueError, match="sayfa-9.*yorum verisi yok"):
        parse_review_page("<html>captcha</html>", "ty-1", "sayfa-9")


@pytest.mark.parametrize("broken", [{"rate": 7}, {"rate": None}, {"reviewId": None}])
def test_review_with_odd_rating_or_no_id_fails_loudly(broken):
    with pytest.raises(ValueError, match="p: yorum 1"):
        parse_review_page(html([{**item(5), **broken}]), "ty-1", "p")


def test_page_with_no_photo_reviews_is_empty_not_an_error():
    page = html([], comment_count=3).replace('"content": []', '"content": null')
    assert parse_review_page(page, "ty-1", "p")[0] == []


def test_review_page_address_comes_from_the_product_address():
    url = "https://www.trendyol.com/beko/cmxt-9120-p-932620065?boutiqueId=61"
    assert review_page_url(url) == "https://www.trendyol.com/beko/cmxt-9120-p-932620065/yorumlar"


@pytest.mark.parametrize("url", ["https://www.hepsiburada.com/x-pm-HBC1", "https://www.trendyol.com/sr?q=beko",
                                 "https://evil.example/beko/x-p-1"])
def test_only_trendyol_product_addresses_are_accepted(url):
    with pytest.raises(ValueError, match="Trendyol ürün adresi"):
        review_page_url(url)


def test_fetch_reads_each_product_and_reports_failures_without_hiding_them():
    products = pd.DataFrame([{"product_id": "ty-1", "url": "https://www.trendyol.com/a/b-p-1"},
                             {"product_id": "ty-2", "url": "https://www.trendyol.com/a/c-p-2"}])
    pages = {"https://www.trendyol.com/a/b-p-1/yorumlar": html([item(10), item(11, rate=1)])}

    def fetch(url):
        if url not in pages:
            raise OSError(f"404 {url}")
        return pages[url]

    table, report = fetch_reviews(fetch, products)
    assert table["review_id"].tolist() == ["ty-10", "ty-11"] and set(table["product_id"]) == {"ty-1"}
    assert report["products_read"] == 1 and report["reviews"] == 2
    assert report["failed"] == {"ty-2": "404 https://www.trendyol.com/a/c-p-2/yorumlar"}
