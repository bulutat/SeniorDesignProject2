"""Score breakdown, own weights in the detail, own tariffs and washes (decision 31). Sample data."""

import pytest
from fastapi.testclient import TestClient

from greenchoice.api.main import create_app
from greenchoice.config import categories_config
from greenchoice.preprocess.tco import lifetime_cost

CFG = categories_config()


@pytest.fixture(scope="module")
def client(sample_db):
    return TestClient(create_app(sample_db[0]))


def ids(client, category):
    return [p["id"] for p in client.get("/api/products", params={"category": category}).json()]


@pytest.mark.parametrize("category", ["refrigerator", "washing_machine"])
def test_the_points_add_up_to_the_score_and_the_impacts_to_the_gap_from_the_average(client, category):
    products = [client.get(f"/api/products/{i}").json() for i in ids(client, category)]
    mean = sum(sum(line["points"] for line in p["breakdown"]) for p in products) / len(products)
    for p in products:
        points = sum(line["points"] for line in p["breakdown"])
        assert points == pytest.approx(p["score"], abs=0.051)  # the score is rounded to one decimal
        assert sum(line["weight"] for line in p["breakdown"]) == pytest.approx(1)
        assert sum(line["impact"] for line in p["breakdown"]) == pytest.approx(points - mean)
        assert {line["criterion"]: line["value"] for line in p["breakdown"]} == p["sub_scores"]
        impacts = {line["criterion"]: line["impact"] for line in p["breakdown"]}
        for e in p["explanations"]:
            assert e["impact"] == pytest.approx(impacts[e["criterion"]], abs=0.051)


def test_the_detail_uses_the_same_own_weights_as_the_list(client):
    # Before: the list was re-ranked but the detail and the comparison kept the standard score.
    own = {"price_advantage": 2, "energy_efficiency": 0, "service": 1}
    text = ",".join(f"{k}:{v}" for k, v in own.items())
    listed = {p["id"]: p for p in client.post("/api/score", json={"category": "refrigerator", "weights": own}).json()}
    for i in listed:
        d = client.get(f"/api/products/{i}", params={"weights": text}).json()
        assert (d["score"], d["label"]) == (listed[i]["score"], listed[i]["label"])
        assert sum(line["points"] for line in d["breakdown"]) == pytest.approx(d["score"], abs=0.051)
        assert all(e["criterion"] != "energy_efficiency" for e in d["explanations"])
    two = list(listed)[:2]
    compared = client.get("/api/compare", params={"ids": ",".join(two), "weights": text}).json()
    assert [p["score"] for p in compared] == [listed[i]["score"] for i in two]


@pytest.mark.parametrize("weights", ["price", "price_advantage:x", "colour:1", "service:-1", "service:nan",
                                     ("energy_efficiency:0,lifetime_cost:0,durability:0,service:0,"
                                      "price_advantage:0,satisfaction:0")])
def test_bad_weights_are_refused(client, weights):
    assert client.get("/api/products/s-rf-01", params={"weights": weights}).status_code == 422


def test_standard_cost_is_the_stored_lifetime_cost(client):
    for category in ("refrigerator", "washing_machine"):
        for i in ids(client, category):
            d = client.get(f"/api/products/{i}").json()
            if d["tco_tl"] is None:
                assert d["cost"] is None
            else:
                assert d["cost"]["total_tl"] == pytest.approx(d["tco_tl"]) and d["cost"]["custom"] is False


def test_own_tariff_and_washes_change_the_cost_but_never_the_score():
    washer = {"category": "washing_machine", "price_tl": 20000.0, "energy_kwh_per_100_cycles": 50.0,
              "water_l_per_cycle": 40.0}
    cost = lifetime_cost(washer, CFG, electricity_price=4.0, water_price=100.0, washes_per_week=5)
    # 260 washes: 130 kWh and 10.4 m3 a year
    assert (cost.electricity_tl_per_year, cost.water_tl_per_year) == (pytest.approx(520), pytest.approx(1040))
    assert cost.total_tl == pytest.approx(20000 + 12 * 1560)


def test_washes_do_not_change_a_refrigerator():
    fridge = {"category": "refrigerator", "price_tl": 30000.0, "energy_kwh_per_year": 200.0}
    assert lifetime_cost(fridge, CFG, washes_per_week=20) == lifetime_cost(fridge, CFG)
    assert lifetime_cost(fridge | {"energy_kwh_per_year": None}, CFG) is None


def test_own_costs_over_the_api(client):
    own = {"electricity_price": 4.321, "washes_per_week": 7}
    for i in ids(client, "washing_machine"):
        standard = client.get(f"/api/products/{i}").json()
        d = client.get(f"/api/products/{i}", params=own).json()
        assert (d["score"], d["label"], d["tco_tl"]) == (standard["score"], standard["label"], standard["tco_tl"])
        if d["cost"]:
            assert d["cost"]["custom"] is True and d["cost"]["total_tl"] > standard["cost"]["total_tl"]


@pytest.mark.parametrize("params", [{"electricity_price": 0}, {"electricity_price": -1}, {"washes_per_week": 0},
                                    {"washes_per_week": 51}, {"water_price": "ucuz"}])
def test_impossible_costs_are_refused(client, params):
    assert client.get("/api/products/s-wm-01", params=params).status_code == 422


def test_cost_options_give_every_tariff_with_its_source(client):
    o = client.get("/api/cost-options").json()
    defaults = CFG["defaults"]
    assert o["electricity"]["price"] == defaults["electricity_price_tl_per_kwh"]
    assert o["water"]["price"] == defaults["water_price_tl_per_m3"]
    assert all(o[k]["source"] and o[k]["date"] for k in ("electricity", "water"))
    assert o["washes_per_week"] * 52 == pytest.approx(220)
