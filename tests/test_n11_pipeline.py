"""n11 end to end with the real PoliteClient over a fake session: robots.txt obeyed, both shops'
candidates selected together, n11 product pages fill rating and energy class, reviews come from
both shops. No network."""

import pandas as pd
import pytest
from test_crawl_trendyol import Response, Session
from test_n11 import card, page, product_page
from test_trendyol_listing import html as ty_html
from test_trendyol_listing import product as ty_product
from test_trendyol_reviews import html as ty_reviews
from test_trendyol_reviews import item as ty_review

from greenchoice.collect.http import PoliteClient
from greenchoice.collect.n11 import page_url
from greenchoice.pipeline import add_candidates, crawl_n11, fetch_shop_reviews, select_candidates

N11, TY = "https://www.n11.com", "https://www.trendyol.com"
ROBOTS = """User-agent: *
Disallow: /*productId=
Disallow: /*categoryId=
Disallow: /*?nofrost*
Disallow: *getProduct*
Disallow: /rest/*
"""
FRIDGES, WASHERS = "/beyaz-esya/buzdolabi", "/beyaz-esya/camasir-makinesi"


def client(tmp_path, pages, robots=ROBOTS):
    session = Session({f"{N11}/robots.txt": Response(200, robots), f"{TY}/robots.txt": Response(200, "User-agent: *\n"),
                       **{u: Response(200, h) for u, h in pages.items()}})
    return session, PoliteClient(min_delay_s=0, cache_dir=tmp_path / "cache", session=session)


def test_crawl_n11_reads_both_categories_politely(tmp_path):
    washers = [card(i, f"Arçelik {i}0140 MX Çamaşır Makinesi", reviews=40 + i) for i in range(1, 4)]
    fridge = card(9, "Bosch KGN55CWE0N No Frost Buzdolabı", brand="Bosch", price=47000.0, cat=1000185)
    session, polite = client(tmp_path, {
        page_url(WASHERS, 1): page(washers[:2], total=3), page_url(WASHERS, 2): page(washers[2:], total=3),
        page_url(FRIDGES, 1): page([fridge])})
    report = crawl_n11(None, tmp_path / "n11.csv", max_pages=10, client=polite)
    assert [u for u in session.calls if "robots" not in u] == [
        page_url(FRIDGES, 1), page_url(WASHERS, 1), page_url(WASHERS, 2)]
    assert report["by_category"] == {"washing_machine": 3, "refrigerator": 1}


def test_a_disallowed_n11_page_is_never_requested(tmp_path):
    session, polite = client(tmp_path, {}, robots="User-agent: *\nDisallow: /beyaz-esya/\n")
    with pytest.raises(PermissionError, match="robots.txt"):
        crawl_n11(["washing_machine"], tmp_path / "x.csv", max_pages=3, client=polite)
    assert session.calls == [f"{N11}/robots.txt"]


def _two_shops(tmp_path):
    ty = pd.DataFrame([{"product_id": "ty-1", "source": "trendyol", "url": f"{TY}/samsung/a-p-1",
                        "category": "washing_machine", "brand_guess": "Samsung",
                        "name": "Samsung WW90CGC04DAEAH Çamaşır Makinesi", "price_tl": 29999.0, "rating_avg": 4.6,
                        "rating_count": 300, "model_code_candidates": "WW90CGC04DAEAH", "source_file": "p",
                        "energy_class": "A"}])
    n11 = pd.DataFrame([
        {"product_id": "n11-7", "source": "n11", "url": f"{N11}/urun/samsung-ww90-7", "category": "washing_machine",
         "brand_guess": "Samsung", "name": "Samsung WW90CGC04DAE Çamaşır Makinesi", "price_tl": 30500.0,
         "rating_avg": None, "rating_count": 40, "model_code_candidates": "WW90CGC04DAE", "source_file": "p",
         "energy_class": None},
        {"product_id": "n11-8", "source": "n11", "url": f"{N11}/urun/lg-f4r5-8", "category": "washing_machine",
         "brand_guess": "LG", "name": "LG F4R5009TSWB Çamaşır Makinesi", "price_tl": 27000.0, "rating_avg": None,
         "rating_count": 35, "model_code_candidates": "F4R5009TSWB", "source_file": "p", "energy_class": None}])
    ty.to_csv(tmp_path / "ty.csv", index=False)
    n11.to_csv(tmp_path / "n11.csv", index=False)
    pd.DataFrame(columns=["product_id", "category", "brand", "model_code"]).to_csv(tmp_path / "old.csv", index=False)


def test_select_reads_both_shops_and_keeps_one_listing_per_model(tmp_path):
    _two_shops(tmp_path)
    report = select_candidates([tmp_path / "ty.csv", tmp_path / "n11.csv"], None, tmp_path / "old.csv",
                               tmp_path / "chosen.csv", target=5, brand_cap=5, min_ratings=30)
    chosen = pd.read_csv(tmp_path / "chosen.csv")
    assert sorted(chosen["product_id"]) == ["n11-8", "ty-1"]  # the n11 Samsung is the same model, fewer ratings
    assert report["washing_machine"]["chosen"] == 2


def test_add_candidates_reads_the_n11_product_page_for_rating_and_energy_class(tmp_path):
    _two_shops(tmp_path)
    select_candidates([tmp_path / "ty.csv", tmp_path / "n11.csv"], None, tmp_path / "old.csv",
                      tmp_path / "chosen.csv", target=5, brand_cap=5, min_ratings=30)
    existing = tmp_path / "pilot.csv"
    pd.DataFrame([{"product_id": "ty-900", "source": "trendyol", "url": f"{TY}/a/b-p-900", "category": "refrigerator",
                   "brand": "Bosch", "model_code": "KGN55CWE0N", "name": "Bosch KGN55CWE0N Buzdolabı",
                   "price_tl": "47025", "rating_count": "1197"}]).to_csv(existing, index=False)
    _, polite = client(tmp_path, {
        f"{N11}/urun/lg-f4r5-8": product_page(rating=("4.3", "35")),
        f"{TY}/samsung/a-p-1": "<html>no product block</html>"})
    report = add_candidates(existing, tmp_path / "chosen.csv", [tmp_path / "ty.csv", tmp_path / "n11.csv"],
                            tmp_path / "v5.csv", tmp_path / "kontrol.csv", fetch_details=True, client=polite)
    rows = pd.read_csv(tmp_path / "v5.csv", dtype=str).set_index("product_id")
    assert (rows.loc["n11-8", "rating_avg"], rows.loc["n11-8", "energy_class"]) == ("4.3", "A")
    assert rows.loc["ty-1", "energy_class"] == "A"  # from the Trendyol category page
    assert list(report["details"]["failed"]) == ["ty-1"]


def test_fetch_reviews_reads_each_shop_from_its_own_allowed_page(tmp_path):
    products = tmp_path / "products.csv"
    pd.DataFrame([{"product_id": "ty-1", "source": "trendyol", "url": f"{TY}/beko/a-p-1"},
                  {"product_id": "n11-8", "source": "n11", "url": f"{N11}/urun/lg-f4r5-8"}]).to_csv(products, index=False)
    _, polite = client(tmp_path, {f"{TY}/beko/a-p-1/yorumlar": ty_reviews([ty_review(10)]),
                                        f"{N11}/urun/lg-f4r5-8": product_page()})
    report = fetch_shop_reviews(products, tmp_path / "reviews.csv", client=polite)
    table = pd.read_csv(tmp_path / "reviews.csv", dtype=str)
    assert sorted(zip(table["review_id"], table["review_source"], strict=True)) == [
        ("n11-5108810520", "n11_page"), ("n11-5109719355", "n11_page"), ("ty-10", "photo")]
    assert report["by_shop"]["n11"]["reviews"] == 2 and report["added"] == 3


def test_trendyol_listing_helpers_still_line_up():  # shared test helpers used above
    assert "PROPS" in ty_html([ty_product(1, "CMX 10120 Çamaşır Makinesi")])
