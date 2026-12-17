"""n11 category and product pages. Synthetic pages with the structure seen on the real site on
2026-12-17 (docs/kaynak-inceleme.md); no network, no real reviews or names."""

import json

import pytest

from greenchoice.collect.n11 import (
    crawl_category,
    extract_model,
    page_url,
    parse_category_page,
    parse_product_page,
    product_page_url,
    targets,
)

IDS = {1000185: "refrigerator", 1000208: "washing_machine"}
WASHERS = "/beyaz-esya/camasir-makinesi"
N11 = "https://www.n11.com"


def card(group, title, brand="Arçelik", price=32177.07, reviews=28, cat=1000208, seller="satici"):
    return {"id": group * 10, "productId": group * 10, "groupId": group, "title": title, "brand": brand,
            "price": price, "displayPrice": price + 100, "totalReviewCount": reviews, "reviewCount": reviews,
            "satisfiedScore": "90", "categoryId": cat, "categoryName": "Çamaşır Makinesi",
            "url": f"/urun/x-{group}?magaza={seller}", "urlWithoutSellerShop": f"/urun/x-{group}"}


def page(cards, total=None, extra="var a = 1;"):
    model = {"seoMetaData": {"title": "a } b { \"c\""}, "totalCount": len(cards) if total is None else total,
             "landingPage": 1, "searchResults": cards}
    return f"<html><script>window.model = {json.dumps(model)};{extra}</script></html>"


WASHER = card(76417732, "Arçelik 11140 MX 1400 Devir 11 KG Çamaşır Makinesi")


def test_model_is_read_even_with_braces_inside_strings():
    assert extract_model(page([WASHER]), "p")["seoMetaData"]["title"] == 'a } b { "c"'


def test_page_without_model_fails_with_its_name():
    with pytest.raises(ValueError, match="s-4.*sayfa verisi yok"):
        extract_model("<html>captcha</html>", "s-4")


def test_category_card_becomes_a_candidate_row():
    items, report = parse_category_page(page([WASHER]), "p1", IDS)
    assert items == [{
        "product_id": "n11-76417732", "source": "n11", "url": f"{N11}/urun/x-76417732",
        "category": "washing_machine", "brand_guess": "Arçelik",
        "name": "Arçelik 11140 MX 1400 Devir 11 KG Çamaşır Makinesi", "price_tl": 32177.07,
        "rating_avg": None, "rating_count": 28, "model_code_candidates": [], "source_file": "p1",
        "energy_class": None}]
    assert report["products"] == 1 and report["total"] == 1


def test_the_same_product_from_two_sellers_is_one_candidate_with_the_larger_count():
    pages = [card(5, "Beko CMX 10120 Çamaşır Makinesi", brand="Beko", reviews=4, seller="a"),
             card(5, "Beko CMX 10120 Çamaşır Makinesi", brand="Beko", reviews=9, seller="b")]
    items, report = parse_category_page(page(pages), "p", IDS)
    assert [(i["product_id"], i["rating_count"]) for i in items] == [("n11-5", 9)]
    assert report["repeats_in_page"] == 1


def test_accessories_and_other_categories_are_skipped():
    pages = [WASHER, card(2, "Çamaşır Makinesi Altlığı", price=300.0),
             card(3, "Bosch Bulaşık Makinesi", cat=1000207, price=25000.0)]
    items, report = parse_category_page(page(pages), "p", IDS)
    assert len(items) == 1 and report["skipped_not_appliance"] == 1 and report["skipped_other_category"] == 1


@pytest.mark.parametrize("broken", [{"price": 0}, {"title": ""}, {"groupId": None}])
def test_card_missing_id_title_or_price_fails_with_page_and_position(broken):
    with pytest.raises(ValueError, match="p: ürün 1"):
        parse_category_page(page([{**WASHER, **broken}]), "p", IDS)


def test_page_urls_use_the_allowed_pg_parameter():
    assert page_url(WASHERS, 1) == f"{N11}{WASHERS}"
    assert page_url(WASHERS, 3) == f"{N11}{WASHERS}?pg=3"


def test_crawl_reads_the_pages_the_first_page_announces():
    first = [card(i, f"Arçelik {i}0140 MX Çamaşır Makinesi") for i in range(1, 3)]
    second = [card(3, "Arçelik 30140 MX Çamaşır Makinesi"), card(1, "Arçelik 10140 MX Çamaşır Makinesi", reviews=99)]
    pages = {page_url(WASHERS, 1): page(first, total=4), page_url(WASHERS, 2): page(second, total=4)}
    calls = []

    def fetch(url):
        calls.append(url)
        return pages[url]

    table, report = crawl_category(fetch, WASHERS, IDS, max_pages=10)
    assert calls == [page_url(WASHERS, 1), page_url(WASHERS, 2)]
    assert dict(zip(table["product_id"], table["rating_count"], strict=True)) == {"n11-1": 99, "n11-2": 28, "n11-3": 28}
    assert report["pages_read"] == 2 and report["pages_announced"] == 2


def test_crawl_stops_on_an_empty_page_and_refuses_an_empty_first_page():
    pages = {page_url(WASHERS, 1): page([WASHER], total=60), page_url(WASHERS, 2): page([], total=0)}
    _, report = crawl_category(pages.__getitem__, WASHERS, IDS, max_pages=10)
    assert report["pages_read"] == 2
    with pytest.raises(ValueError, match="ürün yok"):
        crawl_category({page_url(WASHERS, 1): page([])}.__getitem__, WASHERS, IDS, max_pages=3)


def test_config_names_both_categories():
    from greenchoice.config import categories_config

    paths, ids = targets(categories_config()["categories"])
    assert paths == {"refrigerator": "/beyaz-esya/buzdolabi", "washing_machine": "/beyaz-esya/camasir-makinesi"}
    assert ids == IDS


def product_page(reviews=None, rating=("4.5", "28"), attrs=None):
    model = {"product": {
        "reviewsPickedWithAlgorithm": reviews if reviews is not None else [
            {"id": 5109719355, "contents": "  Çok   sessiz, memnunuz. ", "score": "100", "createdDate": "12/12/2026",
             "buyerName": "Ad Soyad", "maskedBuyerName": "A** S**"},
            {"id": 5108810520, "contents": "Kapı contası iki ayda bozuldu.", "score": "40",
             "createdDate": "10/10/2026", "buyerName": "Ad Soyad"}],
        "productAttributes": attrs if attrs is not None else [
            {"key": "Enerji Sınıfı", "seoName": "a", "value": "A(Yeni Enerji Sınıfı)"}, {"key": "Yıkama Kapasitesi", "seoName": "11", "value": "11 KG"}]},
        "jsonLDProduct": {"aggregateRating": {"ratingValue": rating[0], "ratingCount": rating[1]}}}
    return f"<script>window.model = {json.dumps(model)};</script>"


def test_product_page_gives_rating_energy_class_and_reviews_without_names():
    facts = parse_product_page(product_page(), "n11-76417732", "u")
    assert (facts["rating_avg"], facts["rating_count"], facts["energy_class"]) == (4.5, 28, "A")
    assert facts["reviews"] == [
        {"review_id": "n11-5109719355", "product_id": "n11-76417732", "rating": 5, "text": "Çok sessiz, memnunuz.",
         "date": "2026-12-12", "truncated": False, "site_aspects": None, "review_source": "n11_page"},
        {"review_id": "n11-5108810520", "product_id": "n11-76417732", "rating": 2,
         "text": "Kapı contası iki ayda bozuldu.", "date": "2026-10-10", "truncated": False, "site_aspects": None,
         "review_source": "n11_page"}]
    assert "Ad Soyad" not in json.dumps(facts)


@pytest.mark.parametrize(("value", "expected"), [("A(Yeni Enerji Sınıfı)", "A"), ("E (Yeni Enerji Sınıfı)", "E"),
                                                 ("A+++", None), ("B", None)])
def test_only_marked_2021_classes_are_taken(value, expected):
    facts = parse_product_page(product_page(attrs=[{"key": "Enerji Sınıfı", "value": value}]), "n11-1", "u")
    assert facts["energy_class"] == expected


def test_review_score_that_is_not_a_star_step_fails_loudly():
    with pytest.raises(ValueError, match="u: yorum 1"):
        parse_product_page(product_page(reviews=[{"id": 1, "contents": "x", "score": "73"}]), "n11-1", "u")


def test_product_without_ratings_has_no_average():
    facts = parse_product_page(product_page(reviews=[], rating=(None, None)), "n11-1", "u")
    assert (facts["rating_avg"], facts["rating_count"], facts["reviews"]) == (None, 0, [])


def test_product_page_address_is_checked():
    assert product_page_url("https://www.n11.com/urun/x-76417732?magaza=a") == "https://www.n11.com/urun/x-76417732"
    with pytest.raises(ValueError, match="n11 ürün adresi"):
        product_page_url("https://www.n11.com/rest/x")
