"""Analysis of the user study on invented answers."""

import json

import pandas as pd
import pytest

from greenchoice.study import COLUMNS, ITEMS
from greenchoice.study_analysis import analyse, compare, holm, read_results, write_report


def session(person, first="S", better=True):
    rows = []
    for place, condition in enumerate((first, "A" if first == "S" else "S"), 1):
        high = condition == "A" and better
        for task in range(4):
            rows.append({"katilimci": person, "kosul": condition, "sira": place, "eminlik": 4 if high else 3,
                         "anlama_dogru": 1 if high else int(task == 0), "tercih": "Skor ve açıklama",
                         "yas_araligi": "18–24", "beyaz_esya": "Evet", "acik_1": "x" if person == "A01" else "",
                         **dict.fromkeys(ITEMS, 5 if high else 3)})
    return pd.DataFrame(rows).reindex(columns=COLUMNS).astype(object).fillna("")


def save(folder, name, *sessions):
    pd.concat(sessions).to_csv(folder / name, index=False, encoding="utf-8-sig")


def test_one_value_per_participant_and_condition(tmp_path):
    save(tmp_path, "sonuclar_A.csv", *[session(f"A0{i}") for i in range(1, 5)])
    save(tmp_path, "sonuclar_B.csv", session("B01", first="A"), session("B02", first="A", better=False))
    save(tmp_path, "sonuclar_deneme.csv", session("D01"))
    report = write_report(tmp_path)
    assert report["participants"] == 6  # the trial is not counted
    m = report["measures"]["anlama"]
    assert (m["n"], m["S"]["median"], m["A"]["median"]) == (6, 0.25, 1.0)
    assert (m["higher_in_A"], m["higher_in_S"], m["r"]) == (5, 0, 1.0)
    assert m["p"] == pytest.approx(0.0625)  # five differences in one direction: 2 / 2**5
    assert "p_holm" not in m and report["measures"]["K1"]["p_holm"] == pytest.approx(7 * 0.0625)
    assert report["by_order"]["first_A"]["n"] == 2 and report["by_order"]["first_A"]["K1"] == {"S": 3.0, "A": 4.0}
    assert report["open_answers"]["acik_1"] == 1
    assert json.loads((tmp_path / "analiz.json").read_text(encoding="utf-8")) == report
    assert len(pd.read_csv(tmp_path / "analiz.csv")) == 9


def test_no_difference_has_no_p_value():
    same = compare(pd.Series([3.0, 4.0]), pd.Series([3.0, 4.0]))
    assert same["p"] is None and same["r"] is None


def test_the_effect_size_has_a_direction():
    assert compare(pd.Series([5.0, 5.0, 5.0]), pd.Series([4.0, 3.0, 2.0]))["r"] == -1.0
    assert compare(pd.Series([3.0, 3.0]), pd.Series([4.0, 2.0]))["r"] == 0.0


def test_holm_keeps_the_order_and_the_limit():
    assert holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None}) == pytest.approx(
        {"a": 0.04, "b": 0.09, "c": 0.09, "d": None})
    assert holm({"a": 0.9, "b": 0.8}) == {"a": 1.0, "b": 1.0}


def test_incomplete_or_missing_results_are_refused(tmp_path):
    with pytest.raises(ValueError, match="henüz oturum"):
        read_results(tmp_path)
    save(tmp_path, "sonuclar_A.csv", session("A01").iloc[:5])
    with pytest.raises(ValueError, match="A01"):
        read_results(tmp_path)


def test_a_single_participant_can_be_read(tmp_path):
    save(tmp_path, "sonuclar_A.csv", session("A01"))
    assert analyse(read_results(tmp_path))["participants"] == 1
