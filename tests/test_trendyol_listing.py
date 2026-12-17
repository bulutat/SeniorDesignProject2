"""Trendyol category pages. Synthetic pages with the structure seen on the real site on
2026-12-17 (docs/kaynak-inceleme.md); no network and no real shop content."""

import json

import pytest

from greenchoice.collect.trendyol_listing import (
    COLUMNS,
    crawl_category,
    page_url,
    parse_category_page,
    targets,
)

IDS = {1271: "refrigerator", 1272: "washing_machine"}
WASHER_PATH = "/camasir-makinesi-x-c103625"


def product(pid, name, brand="Beko", price=27980.0, cat=(1272, "Çamaşır Makinesi"), rating=(4.52, 130),
            energy="A"):
    attrs = [{"attributeName": "Enerji Sınıfı", "attributeValueName": energy, "isEnergyClass": True},
             {"attributeName": "Enerji Sınıf Aralığı", "attributeValueName": "A'dan G'ye"}] if energy else []
    avg, count = rating
    return {"id": pid, "name": name, "brand": brand, "category": {"id": cat[0], "name": cat[1]},
            "price": {"current": price, "discountedPrice": price, "currency": "TL"},
            "ratingScore": {"averageRating": avg, "totalCount": count},
            "url": f"/{brand.lower()}/urun-p-{pid}?boutiqueId=61&merchantId=1",
            "productCardAttributes": {"attributes": attrs}}


def html(products, total=None, page_index=1, page_type="search"):
    props = {"context": {"pageConfig": {"pageType": page_type}},
             "data": {"products": products, "total": len(products) if total is None else total,
                      "pageIndex": page_index}}
    return ('<html><script type="application/ld+json">{"@type": "ItemList"}</script>'
            f'<script>window["__single-search-result__PROPS"]={json.dumps(props)}</script></html>')


WASHER = product(932620065, "CMXT 9120 9 Kg Çamaşır Makinesi")
FRIDGE = product(346204578, "KGN55CWE0N 483 Lt No Frost Kombi Tipi Buzdolabı", brand="Bosch",
                 price=47025.0, cat=(1271, "Buzdolabı"), rating=(4.6, 1197), energy="E")


def test_reads_product_facts_from_the_page_json():
    items, report = parse_category_page(html([WASHER, FRIDGE]), "p1", IDS)
    washer, fridge = items
    assert washer == {
        "product_id": "ty-932620065", "source": "trendyol",
        "url": "https://www.trendyol.com/beko/urun-p-932620065", "category": "washing_machine",
        "brand_guess": "Beko", "name": "Beko CMXT 9120 9 Kg Çamaşır Makinesi", "price_tl": 27980.0,
        "rating_avg": 4.52, "rating_count": 130, "model_code_candidates": [], "source_file": "p1",
        "energy_class": "A",
    }
    assert set(washer) == set(COLUMNS)
    assert fridge["category"] == "refrigerator" and fridge["energy_class"] == "E"
    assert fridge["model_code_candidates"] == ["KGN55CWE0N"]
    assert report == {"page_type": "search", "total": 2, "cards": 2, "products": 2,
                      "skipped_other_category": 0, "skipped_not_appliance": 0,
                      "skipped_category_mismatch": 0, "energy_class_old_scale": 0,
                      "energy_class_unclear": 0, "energy_class_conflict": 0}


def test_brand_is_not_repeated_when_the_name_already_starts_with_it():
    items, _ = parse_category_page(html([product(1, "BEKO CMX 10120 Çamaşır Makinesi")]), "p", IDS)
    assert items[0]["name"] == "BEKO CMX 10120 Çamaşır Makinesi"


def test_accessories_dryers_and_other_shop_categories_are_skipped_and_counted():
    pages = [WASHER,
             product(2, "Çamaşır Makinesi Filtre Temizleme Aparatı", brand="Take Away", price=529.62),
             product(3, "9 kg Isı Pompalı Kurutma Makinesi", price=18600.0, cat=(1276, "Kurutma Makinesi")),
             product(4, "Mini Çamaşır Makinesi Şarjlı", brand="Volty", price=2361.67)]
    items, report = parse_category_page(html(pages), "p", IDS)
    assert [i["product_id"] for i in items] == ["ty-932620065"]
    assert report["skipped_not_appliance"] == 2 and report["skipped_other_category"] == 1


def test_title_and_shop_category_must_agree():
    odd = product(5, "No Frost Buzdolabı", cat=(1272, "Çamaşır Makinesi"), price=30000.0)
    items, report = parse_category_page(html([odd]), "p", IDS)
    assert items == [] and report["skipped_category_mismatch"] == 1


def test_pre_2021_energy_classes_are_not_used():
    items, report = parse_category_page(html([product(6, "CMX 10120 Çamaşır Makinesi", energy="A+++")]), "p", IDS)
    assert items[0]["energy_class"] is None and report["energy_class_old_scale"] == 1


def test_product_without_ratings_has_no_average():
    items, _ = parse_category_page(html([product(7, "CMX 9120 Çamaşır Makinesi", rating=(0, 0))]), "p", IDS)
    assert (items[0]["rating_avg"], items[0]["rating_count"]) == (None, 0)


def test_page_without_listing_data_fails_with_its_name():
    with pytest.raises(ValueError, match="sayfa-3.*ürün listesi verisi yok"):
        parse_category_page("<html>captcha</html>", "sayfa-3", IDS)


@pytest.mark.parametrize("broken", [{"price": {}}, {"name": " "}, {"id": None}])
def test_product_missing_id_name_or_price_fails_with_page_and_position(broken):
    with pytest.raises(ValueError, match=r"p: ürün 2"):
        parse_category_page(html([WASHER, {**FRIDGE, **broken}]), "p", IDS)


def test_page_urls_use_only_the_allowed_pagination_parameter():
    assert page_url(WASHER_PATH, 1) == "https://www.trendyol.com/camasir-makinesi-x-c103625"
    assert page_url(WASHER_PATH, 3) == "https://www.trendyol.com/camasir-makinesi-x-c103625?pi=3"


class FakeShop:
    """Serves canned pages by URL and records requests. A missing page answers like the real site
    past the last page: HTTP 404."""

    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def __call__(self, url):
        self.calls.append(url)
        if url not in self.pages:
            raise NotFound(url)
        return self.pages[url]


class NotFound(OSError):
    def __init__(self, url):
        super().__init__(f"404 {url}")
        self.response = type("Response", (), {"status_code": 404})()


def test_crawl_reads_every_page_the_first_page_announces_and_drops_repeats():
    first = [product(i, f"CMX {i}0120 Çamaşır Makinesi") for i in range(1, 4)]
    second = [product(3, "CMX 30120 Çamaşır Makinesi"), product(4, "CMX 40120 Çamaşır Makinesi")]
    shop = FakeShop({page_url(WASHER_PATH, 1): html(first, total=5),
                     page_url(WASHER_PATH, 2): html(second, total=5, page_index=2)})
    table, report = crawl_category(shop, WASHER_PATH, IDS, max_pages=10)
    assert shop.calls == [page_url(WASHER_PATH, 1), page_url(WASHER_PATH, 2)]
    assert list(table.columns) == COLUMNS
    assert sorted(table["product_id"]) == ["ty-1", "ty-2", "ty-3", "ty-4"]
    assert report["pages_read"] == 2 and report["pages_announced"] == 2 and report["repeats_dropped"] == 1
    assert table["model_code_candidates"].tolist()[0] == ""  # joined with " | " like import-listings


def test_crawl_stops_at_max_pages():
    shop = FakeShop({page_url(WASHER_PATH, 1): html([WASHER], total=300)})
    _, report = crawl_category(shop, WASHER_PATH, IDS, max_pages=1)
    assert report["pages_read"] == 1 and report["stopped_at_max_pages"] is True


def test_listing_that_shrank_during_the_crawl_ends_at_the_404():
    shop = FakeShop({page_url(WASHER_PATH, 1): html([WASHER], total=72)})
    table, report = crawl_category(shop, WASHER_PATH, IDS, max_pages=10)
    assert len(table) == 1 and report["ended_early"] == page_url(WASHER_PATH, 2)


def test_wrong_category_address_fails_loudly():
    shop = FakeShop({page_url("/x-c1272", 1): html([], page_type="no_result")})
    with pytest.raises(ValueError, match="no_result"):
        crawl_category(shop, "/x-c1272", IDS, max_pages=5)


def test_first_page_errors_are_not_swallowed():
    with pytest.raises(NotFound):
        crawl_category(FakeShop({}), WASHER_PATH, IDS, max_pages=5)


def test_config_names_a_plain_category_page_for_both_categories():
    from greenchoice.config import categories_config

    paths, ids = targets(categories_config()["categories"])
    assert paths == {"refrigerator": "/buzdolabi-x-c103623", "washing_machine": "/camasir-makinesi-x-c103625"}
    assert ids == IDS


@pytest.mark.parametrize("path", ["/camasir-makinesi-x-c103625?sst=MOST_RATED", "camasir-x-c1", "/sr", None])
def test_config_with_a_query_or_odd_path_is_refused(path):
    with pytest.raises(ValueError, match="washing_machine: trendyol.listing_path"):
        targets({"washing_machine": {"trendyol": {"listing_path": path, "category_id": 1272}}})


@pytest.mark.parametrize("cid", ["1272", 0, -5, True])
def test_config_category_id_must_be_a_positive_whole_number(cid):
    with pytest.raises(ValueError, match="category_id"):
        targets({"washing_machine": {"trendyol": {"listing_path": WASHER_PATH, "category_id": cid}}})


def _with_attrs(item, *attrs):
    return {**item, "productCardAttributes": {"attributes": [
        {"attributeName": name, "attributeValueName": value} for name, value in attrs]}}


def test_new_scale_class_written_with_its_note_is_read():
    """Real pages (2026-12-17) mostly write "E (Yeni Enerji Sınıfı)", without a range attribute."""
    item = _with_attrs(FRIDGE, ("Toplam Hacim", "451-475 L"), ("Enerji Sınıfı", "E (Yeni Enerji Sınıfı)"))
    items, report = parse_category_page(html([item]), "p", IDS)
    assert items[0]["energy_class"] == "E" and report["energy_class_old_scale"] == 0


def test_bare_letter_without_the_a_to_g_range_is_not_trusted():
    """A bare "B" could be the old scale (A+++ ... D) as well as the new one."""
    items, report = parse_category_page(html([_with_attrs(FRIDGE, ("Enerji Sınıfı", "B"))]), "p", IDS)
    assert items[0]["energy_class"] is None and report["energy_class_unclear"] == 1


def test_class_that_contradicts_the_title_is_dropped():
    """Seen on a real page: the title says "E Enerji Sınıfı", the seller's attribute says "A"."""
    item = _with_attrs(product(8, "AL 355 BE E Enerji Sınıfı 437 L Statik Buzdolabı", brand="Altus",
                               price=25999.0, cat=(1271, "Buzdolabı")),
                       ("Enerji Sınıfı", "A"), ("Enerji Sınıf Aralığı", "A'dan G'ye"))
    items, report = parse_category_page(html([item]), "p", IDS)
    assert items[0]["energy_class"] is None and report["energy_class_conflict"] == 1
