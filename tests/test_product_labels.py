"""Choosing and labelling products by hand. Products and reviews are invented; no server is used."""

import json

import pandas as pd
import pytest

from greenchoice.product_labels import (
    PAGE,
    ProductSheet,
    collect,
    model_groups,
    product_sheet,
    select_for_labels,
    write_pool,
)

CATEGORIES = {"washing_machine": {"name": "Çamaşır Makinesi", "lifetime_years": 12},
              "refrigerator": {"name": "Buzdolabı", "lifetime_years": 12}}
HIDDEN = ("score", "label", "imputed", "durability", "c_energy", "contribution")


def make_products(n=8):
    rows = []
    for category in CATEGORIES:
        for i in range(n):
            code = f"{category[:3].upper()}{i:04d}X"
            rows.append({"product_id": f"ty-{category[0]}{i}", "source": "trendyol",
                         "url": f"https://example.com/{category[0]}{i}", "category": category,
                         "brand": "Marka", "model_code": code, "name": f"Marka {code} Deneme",
                         "price_tl": 10000.0 + 1000 * i, "energy_class": "A" if i % 2 else None,
                         "energy_source": "shop", "capacity": 9.0, "noise_db": None,
                         "warranty_years": 3.0, "rating_avg": 4.5, "rating_count": 1234.0,
                         "annual_kwh": 100.0 if i == 0 else None, "tco_tl": 25000.0 if i == 0 else None})
    return pd.DataFrame(rows)


def make_reviews(products, per_product=10):
    return pd.DataFrame([{"review_id": f"{pid}-{k}", "product_id": pid, "rating": 5 if k else 1,
                          "text": f"yorum {k}"} for pid in products["product_id"] for k in range(per_product)])


@pytest.fixture
def folder(tmp_path):
    products = make_products()
    write_pool(products, make_reviews(products), CATEGORIES, tmp_path / "p", per_category=6)
    return tmp_path / "p"


def read(path):
    return pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False).set_index("product_id")


def test_listings_of_one_model_are_chosen_once():
    products = make_products(3)
    twin = products.iloc[[0]].assign(product_id="n11-1", model_code=None, name="Marka was0000x 9 kg Beyaz")
    products = pd.concat([products, twin], ignore_index=True)
    groups = model_groups(products)
    assert groups["n11-1"] == groups["ty-w0"] and groups.nunique() == 6
    reviews = pd.concat([make_reviews(products), make_reviews(twin, 3).assign(
        review_id=lambda d: "more-" + d["review_id"])])
    pool = select_for_labels(products, reviews, 3, 5, 1)
    assert "n11-1" in set(pool["product_id"]) and "ty-w0" not in set(pool["product_id"])  # more reviews


def test_products_with_few_reviews_are_left_out():
    products = make_products(4)
    reviews = make_reviews(products)
    reviews = reviews[(reviews["product_id"] != "ty-w1") | (reviews["review_id"] < "ty-w1-4")]
    assert "ty-w1" not in set(select_for_labels(products, reviews, 3, 5, 1)["product_id"])
    with pytest.raises(ValueError, match="washing_machine"):
        select_for_labels(products, reviews, 4, 5, 1)


def test_first_fifty_are_shared_and_the_rest_is_split():
    products = make_products(80)
    pool = select_for_labels(products, make_reviews(products, 5), 75, 5, 1)
    a, b = product_sheet(pool, "A", 1), product_sheet(pool, "B", 1)
    assert len(pool) == 150 and len(a) == len(b) == 100
    assert set(a["product_id"][:50]) == set(b["product_id"][:50])
    assert list(a["product_id"][:50]) != list(b["product_id"][:50])
    assert not set(a["product_id"][50:]) & set(b["product_id"][50:])
    assert set(a["product_id"]) | set(b["product_id"]) == set(pool["product_id"])
    for sheet in (a, b):  # one category at a time, both categories in each half
        for start in range(0, 100, 25):
            assert sheet["category"][start:start + 25].nunique() == 1
        assert sheet["category"][50:].value_counts().tolist() == [25, 25]


def test_facts_hold_nothing_the_system_concluded(folder):
    facts = json.loads((folder / "urunler.json").read_text(encoding="utf-8"))
    assert len(facts) == 12
    one = facts[next(iter(facts))]
    assert set(one) == {"name", "category", "url", "shop", "facts", "stars", "reviews"}
    keys = " ".join([*one, *(k for f in one["facts"] for k in f), *(k for r in one["reviews"] for k in r)])
    assert not any(word in keys for word in HIDDEN)
    payload = ProductSheet(folder / "urun_etiket_A.csv").payload()
    assert set(payload["rows"][0]) - set(one) == {"id", "label", "note", "checked"}
    assert all(r["label"] == "" for r in payload["rows"])


def test_unknown_values_stay_unknown_and_numbers_are_turkish(folder):
    facts = json.loads((folder / "urunler.json").read_text(encoding="utf-8"))
    for pid, product in facts.items():
        values = {f["name"]: f["value"] for f in product["facts"]}
        assert values["Gürültü"] is None
        assert (values["12 yıllık toplam maliyet"] == "25.000 TL") == (pid in ("ty-w0", "ty-r0"))
        assert values["Kullanıcı puanı"] == "4,5 / 5 (1.234 oy)" and product["stars"] == [9, 0, 0, 0, 1]
        assert values["Enerji sınıfı"] in (None, "A (satıcının beyanı)")


def test_save_writes_one_label_and_refuses_anything_else(folder):
    path = folder / "urun_etiket_A.csv"
    sheet = ProductSheet(path)
    item, before = sheet.table["product_id"][3], path.read_bytes()
    for cells in ({}, {"label": "iyi"}):
        with pytest.raises(ValueError, match="seçin"):
            sheet.save(item, cells, "")
    with pytest.raises(ValueError, match="yok"):
        sheet.save("ty-none", {"label": "neutral"}, "")
    assert path.read_bytes() == before
    assert sheet.save(item, {"label": "not_recommended"}, " pahalı ") == 1
    assert read(path).loc[item, ["label", "checked", "note"]].tolist() == ["not_recommended", "x", "pahalı"]


def test_a_failed_write_does_not_count_as_saved(folder, monkeypatch):
    sheet = ProductSheet(folder / "urun_etiket_A.csv")

    def locked(*args):
        raise PermissionError

    monkeypatch.setattr("greenchoice.nlp.label_tool.os.replace", locked)
    with pytest.raises(ValueError, match="Excel"):
        sheet.save(sheet.table["product_id"][0], {"label": "neutral"}, "")
    assert sheet.done() == 0 and not list(folder.glob("*kaydediliyor*"))


def test_an_existing_folder_is_never_overwritten(folder):
    products = make_products()
    with pytest.raises(ValueError, match="üzerine yazılmaz"):
        write_pool(products, make_reviews(products), CATEGORIES, folder, per_category=6)


def test_page_does_not_choose_a_label_by_itself():
    assert 'let data = null, i = 0, label = ""' in PAGE and "/api/save" in PAGE


# ---- collecting the two finished sheets ----------------------------------------------------------

@pytest.fixture
def finished(tmp_path):
    products = make_products(80)
    path = tmp_path / "p"
    write_pool(products, make_reviews(products, 5), CATEGORIES, path)
    for name in "AB":
        file = path / f"urun_etiket_{name}.csv"
        read(file).assign(label="neutral", checked="x").reset_index().to_csv(
            file, index=False, encoding="utf-8-sig")
    return path


def change(path, product, **values):
    table = read(path)
    for column, value in values.items():
        table.loc[product, column] = value
    table.reset_index().to_csv(path, index=False, encoding="utf-8-sig")


def test_nothing_is_reported_before_both_finish_the_shared_products(finished, tmp_path):
    first = read(finished / "urun_etiket_B.csv").index[0]
    change(finished / "urun_etiket_B.csv", first, checked="", label="")
    with pytest.raises(ValueError, match="'B': 1"):
        collect(finished, tmp_path / "out")
    assert not (tmp_path / "out").exists() and not (finished / "urun_uzlasma.csv").exists()


def test_disagreements_wait_for_a_decision(finished, tmp_path):
    out = tmp_path / "out"
    a = finished / "urun_etiket_A.csv"
    one, two = read(a).index[:2]
    change(a, one, label="recommended")
    change(a, two, label="not_recommended")
    report = collect(finished, out)
    assert (report["shared"], report["undecided"], report["gold_products"]) == (50, 2, 148)
    assert report["same_label"] == 0.96 and report["opposite"] == 0
    assert len(pd.read_csv(out / "product_labels.csv")) == 200
    change(finished / "urun_uzlasma.csv", one, decision="Önerilir")
    report = collect(finished, out)
    gold = pd.read_csv(out / "product_gold.csv").set_index("product_id")
    assert report["undecided"] == 1 and gold.loc[one].tolist() == ["recommended", "decided"]
    assert two not in gold.index and gold["source"].value_counts()["single_B"] == 50
    change(finished / "urun_uzlasma.csv", two, decision="belki")
    with pytest.raises(ValueError, match="belki"):
        collect(finished, out)
