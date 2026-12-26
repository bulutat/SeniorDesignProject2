"""The same product listed by another shop (decision 47). Synthetic rows."""

import sqlite3

import pandas as pd
from fastapi.testclient import TestClient

from greenchoice.api.main import create_app
from greenchoice.listings import other_listing_ids, shop_name


def features(*overrides):
    base = {"category": "washing_machine", "source": "trendyol", "name": "Altus AL 81 8 KG",
            "energy_class": "A", "capacity": 8.0, "model_code": None}
    rows = [{**base, "product_id": f"p{i}", **o} for i, o in enumerate(overrides)]
    return pd.DataFrame(rows)


def test_same_name_in_another_shop_matches_regardless_of_case_and_spacing():
    table = features({}, {"source": "n11", "name": "ALTUS AL 81  8 kg "}, {"source": "hepsiburada"})
    assert other_listing_ids(table, "p0") == ["p1", "p2"]
    assert other_listing_ids(table, "p1") == ["p0", "p2"]


def test_turkish_letters_do_not_separate_two_spellings():
    table = features({"name": "Arçelik ÇAMAŞIR Makinesi"}, {"source": "n11", "name": "Arçelik Çamaşır makinesi"})
    assert other_listing_ids(table, "p0") == ["p1"]


def test_a_different_name_shop_or_category_is_not_the_same_product():
    table = features({}, {"source": "n11", "name": "Altus AL 81 9 KG"},
                     {}, {"source": "n11", "category": "refrigerator"}, {"source": "n11", "name": "Altus AL 81 8 KG D"})
    assert other_listing_ids(table, "p0") == []


def test_conflicting_facts_are_not_the_same_product():
    table = features({"model_code": "AL81"},
                     {"source": "n11", "energy_class": "B"},
                     {"source": "n11", "capacity": 9.0},
                     {"source": "n11", "model_code": "AL82"})
    assert other_listing_ids(table, "p0") == []


def test_a_missing_fact_is_not_a_conflict():
    table = features({"model_code": "AL81"},
                     {"source": "n11", "capacity": None, "energy_class": None, "model_code": "al81"})
    assert other_listing_ids(table, "p0") == ["p1"]


def test_shop_names():
    assert [shop_name(s) for s in ("trendyol", "hepsiburada", "n11", "other")] == [
        "Trendyol", "Hepsiburada", "n11", "other"]


def test_detail_lists_the_other_shop_with_the_same_score_as_its_own_page(sample_db, tmp_path):
    path = tmp_path / "twin.db"
    path.write_bytes(sample_db[0].read_bytes())
    with sqlite3.connect(path) as con:
        con.execute("UPDATE product_features SET name='Twin fridge', source='trendyol', energy_class='C', "
                    "capacity=NULL, model_code=NULL WHERE product_id='s-rf-01'")
        con.execute("UPDATE product_features SET name='twin FRIDGE', source='n11', energy_class='C', "
                    "capacity=NULL, model_code=NULL WHERE product_id='s-rf-02'")
    client = TestClient(create_app(path))

    for weights in ({}, {"weights": "price_advantage:1,durability:0"}):
        (other,) = client.get("/api/products/s-rf-01", params=weights).json()["other_listings"]
        own = client.get("/api/products/s-rf-02", params=weights).json()
        assert other == {"id": "s-rf-02", "shop": "n11", "price_tl": own["price_tl"], "score": own["score"],
                         "label": own["label"], "low_data": own["low_data"]}
    assert client.get("/api/products/s-rf-03").json()["other_listings"] == []
    assert client.get("/api/products/s-rf-01").json()["shop"] == "Trendyol"
