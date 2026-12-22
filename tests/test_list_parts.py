"""What the list needs to draw the score strip and the lifetime cost (decision 33). Sample data."""

import contextlib
import shutil
import sqlite3

import pytest
from fastapi.testclient import TestClient

from greenchoice.api.main import create_app
from greenchoice.config import categories_config

CATEGORIES = ["refrigerator", "washing_machine"]


@pytest.fixture(scope="module")
def client(sample_db):
    return TestClient(create_app(sample_db[0]))


def listed(client, category, **params):
    return client.get("/api/products", params={"category": category, **params}).json()


@pytest.mark.parametrize("category", CATEGORIES)
def test_the_listed_points_add_up_to_the_score(client, category):
    weights = categories_config()["categories"][category]["weights"]
    products = listed(client, category)
    assert products
    for p in products:
        assert list(p["points"]) == list(weights)
        assert sum(p["points"].values()) == pytest.approx(p["score"], abs=0.1)
        assert all(0 <= v <= 100 * weights[k] + 0.01 for k, v in p["points"].items())


@pytest.mark.parametrize("category", CATEGORIES)
def test_the_list_and_the_detail_say_the_same(client, category):
    for p in listed(client, category):
        d = client.get(f"/api/products/{p['id']}").json()
        assert p["points"] == {line["criterion"]: pytest.approx(line["points"], abs=0.006) for line in d["breakdown"]}
        assert p["imputed"] == d["imputed"]
        assert p["n_reviews"] == d["review_stats"]["n_reviews"]
        assert p["total_cost_tl"] == (d["cost"] and pytest.approx(d["cost"]["total_tl"]))


def test_some_sample_product_has_an_imputed_criterion(client):
    # Otherwise the comparison above would only compare empty lists.
    assert any(p["imputed"] for c in CATEGORIES for p in listed(client, c))


def test_own_weights_change_the_points_too(client):
    only_price = {k: float(k == "price_advantage") for k in categories_config()["criteria"]}
    res = client.post("/api/score", json={"category": "refrigerator", "weights": only_price}).json()
    for p in res:
        assert p["points"]["price_advantage"] == pytest.approx(p["score"], abs=0.1)
        assert sum(v for k, v in p["points"].items() if k != "price_advantage") == 0


@pytest.mark.parametrize("own_weights", [False, True])
def test_own_tariff_changes_the_listed_cost_but_not_the_score(client, own_weights):
    def ask(**params):
        if not own_weights:
            return listed(client, "refrigerator", **params)
        body = {"category": "refrigerator", "weights": {"price_advantage": 1}}
        return client.post("/api/score", json=body, params=params).json()

    before, after = ask(), ask(electricity_price=10)
    assert [p["score"] for p in after] == [p["score"] for p in before]
    known = [(a, b) for a, b in zip(after, before, strict=True) if b["total_cost_tl"] is not None]
    assert known
    assert all(a["total_cost_tl"] > b["total_cost_tl"] for a, b in known)


def test_an_impossible_tariff_is_refused_on_the_list(client):
    assert client.get("/api/products", params={"electricity_price": 0}).status_code == 422


def test_the_list_does_not_offer_weights_it_would_ignore(client):
    names = {p["name"] for p in client.get("/openapi.json").json()["paths"]["/api/products"]["get"]["parameters"]}
    assert "electricity_price" in names
    assert "weights" not in names


def test_categories_give_the_lifetime_the_cost_is_counted_over(client):
    cfg = categories_config()["categories"]
    assert {c["id"]: c["lifetime_years"] for c in client.get("/api/categories").json()} == {
        k: v["lifetime_years"] for k, v in cfg.items()}


def test_products_in_a_chat_answer_carry_the_points(client):
    res = client.post("/api/chat", json={"action": "energy", "category": "refrigerator"}).json()
    assert res["products"] and all(p["points"] for p in res["products"])


def test_a_score_that_is_not_a_weighted_sum_has_no_points(sample_db, tmp_path):
    copy = tmp_path / "other_method.db"
    shutil.copy(sample_db[0], copy)
    with contextlib.closing(sqlite3.connect(copy)) as con, con:
        con.execute("UPDATE scores SET method = 'another_method'")
    products = TestClient(create_app(copy)).get("/api/products").json()
    assert products and all(p["points"] == {} for p in products)
