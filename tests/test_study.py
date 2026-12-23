"""User study: pair selection and the results file. All products are invented."""

import json
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from greenchoice.config import criteria_ids
from greenchoice.scoring.weighted import WeightedScorer
from greenchoice.study import COLUMNS, GROUPS, ITEMS, StudySessions, build_study, write_study


def make_tables(n=40):
    rng = np.random.default_rng(1)
    rows = []
    for category, size in (("refrigerator", 480), ("washing_machine", 9)):
        for i in range(n):
            rows.append({"product_id": f"{category[0]}{i}", "category": category, "brand": f"Marka{i % 8}",
                         "model_code": None, "name": f"Marka{i % 8} {category} model{i}", "price_tl": 20000 + 500.0 * i,
                         "energy_class": "C", "capacity": size, "n_reviews": 20, "imputed": "",
                         **{f"c_{c}": v for c, v in zip(criteria_ids(), 0.4 + 0.5 * rng.random(6), strict=True)}})
    features = pd.DataFrame(rows)
    features.loc[0, "imputed"] = "lifetime_cost"
    features.loc[1, "n_reviews"] = 4
    scores = WeightedScorer().score(features)
    scores["explanations_json"] = json.dumps([{"direction": "positive", "text": "Açıklama."}])
    return features, scores, features[["product_id", "category", "brand", "model_code", "name"]]


@pytest.fixture(scope="module")
def study():
    return build_study(*make_tables(), seed=1)


@pytest.fixture
def folder(study, tmp_path):
    write_study(study, tmp_path / "s")
    return tmp_path / "s"


def answers(payload, study, **changes):
    correct = {p["id"]: p["correct"] for p in study["pairs"]}
    return {"consent": True, "age": "18–24", "bought": "Evet", "energy": 4, "preference": "Skor ve açıklama",
            "open_1": "yok\nbir şey", "open_2": "",
            "tasks": {p["id"]: {"choice": p["products"][0]["id"], "sure": 3, "reason": correct[p["id"]]}
                      for p in payload["pairs"]},
            "ratings": {c: dict.fromkeys(ITEMS, 5 if c == "A" else 2) for c in "SA"}, **changes}


def test_pairs_follow_the_rules(study):
    assert Counter((p["set"], p["category"]) for p in study["pairs"]) == {
        (s, c): 2 for s in (1, 2) for c in ("refrigerator", "washing_machine")}
    shown = [q["id"] for p in study["pairs"] for q in p["products"]] + [study["example"]["id"]]
    assert len(set(shown)) == 17 and not {"r0", "r1"} & set(shown)
    for p in study["pairs"]:
        high, low = p["products"][p["higher"]], p["products"][1 - p["higher"]]
        assert 3 <= high["score"] - low["score"] <= 10
        assert high["name"].split()[0] != low["name"].split()[0]
        lead = {a["id"]: a["points"] - b["points"] for a, b in zip(high["criteria"], low["criteria"], strict=True)}
        assert p["correct"] == max(lead, key=lead.get)
        assert p["correct"] in p["options"] and len(set(p["options"])) == 4 and p["options"][-1] == "bilmiyorum"
        assert high["score"] == pytest.approx(sum(c["points"] for c in high["criteria"]), abs=0.4)
    for number in (1, 2):
        part = [p for p in study["pairs"] if p["set"] == number]
        for category in ("refrigerator", "washing_machine"):
            two = [p for p in part if p["category"] == category]
            assert two[0]["correct"] != two[1]["correct"]
            assert any(p["products"][p["higher"]]["price"] > p["products"][1 - p["higher"]]["price"] for p in two)
    assert sum(p["higher"] == 0 for p in study["pairs"]) == 4


def test_pairs_are_not_replaced(study, folder):
    with pytest.raises(ValueError, match="boş değil"):
        write_study(study, folder)


def test_groups_balance_order_and_sets():
    assert Counter(order[0][0] for order in GROUPS.values()) == {"S": 2, "A": 2}
    assert Counter(part for order in GROUPS.values() for part in order) == {
        (c, s): 2 for c in "SA" for s in (1, 2)}


def test_a_session_is_saved_and_the_next_group_follows(study, folder):
    sessions = StudySessions(folder, "A")
    first = sessions.payload()
    assert (first["participant"], first["group"], first["trial"]) == ("A01", 1, False)
    assert not any("correct" in p for p in first["pairs"])  # the browser never gets the answer
    wrong = answers(first, study)
    wrong["tasks"]["C1"]["reason"] = "bilmiyorum"
    assert sessions.save("A01", wrong) == 1
    table = pd.read_csv(folder / "sonuclar_A.csv", encoding="utf-8-sig")
    assert list(table.columns) == COLUMNS and len(table) == 8
    assert table["kosul"].tolist() == ["S"] * 4 + ["A"] * 4
    assert table.set_index("cift_id")["anlama_dogru"].to_dict() == {f"C{i}": int(i != 1) for i in range(1, 9)}
    assert set(table.loc[table["kosul"] == "A", "K1"]) == {5} and set(table.loc[table["kosul"] == "S", "K7"]) == {2}
    assert table["acik_1"][0] == "yok bir şey"
    again = StudySessions(folder, "A").payload()  # after a restart
    assert (again["participant"], again["group"]) == ("A02", 2)
    with pytest.raises(ValueError, match="zaten kayıtlı"):
        sessions.save("A01", wrong)


def test_the_two_researchers_and_trials_stay_apart(study, folder):
    trial = StudySessions(folder, "deneme")
    trial.save("D01", answers(trial.payload(), study))
    other = StudySessions(folder, "B").payload()
    assert (other["participant"], other["group"]) == ("B01", 3)
    assert not (folder / "sonuclar_A.csv").exists()


@pytest.mark.parametrize("change", [{"consent": False}, {"age": "17"}, {"energy": 6}, {"energy": True},
                                    {"preference": None}, {"tasks": {}}, {"ratings": {}}])
def test_incomplete_answers_are_not_saved(study, folder, change):
    sessions = StudySessions(folder, "A")
    with pytest.raises(ValueError):
        sessions.save("A01", answers(sessions.payload(), study, **change))
    assert sessions.done() == 0 and len(pd.read_csv(folder / "sonuclar_A.csv")) == 0
