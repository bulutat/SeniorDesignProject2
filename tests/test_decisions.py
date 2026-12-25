"""The page for shared decisions. Reviews and products are invented; no server or network is used."""

import json

import pandas as pd
import pytest

from greenchoice.decisions import RULES, DecisionSheet
from greenchoice.nlp.labels import aspect_names


def write(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    return path


@pytest.fixture
def reviews(tmp_path):
    write(tmp_path / "etiketleme_A.csv", [{"review_id": "r1", "note": "kısa süre"}])
    return write(tmp_path / "uzlasma.csv", [
        {"review_id": "r1", "aspect": "service", "A": "pos", "B": "", "decision": "", "text": "servis hızlıydı"},
        {"review_id": "r1", "aspect": "failure", "A": "", "B": "neg", "decision": "", "text": "servis hızlıydı"},
        {"review_id": "r2", "aspect": "noise", "A": "pos,neg", "B": "neg", "decision": "pos, neg", "text": "bazen sesli"}])


@pytest.fixture
def products(tmp_path):
    facts = {"p1": {"name": "Marka X", "facts": [], "reviews": []}}
    (tmp_path / "urunler.json").write_text(json.dumps(facts), encoding="utf-8")
    return write(tmp_path / "urun_uzlasma.csv",
                 [{"product_id": "p1", "name": "Marka X", "A": "nötr", "B": "önerilir", "decision": ""}])


def saved(path):
    return pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)["decision"].tolist()


def test_both_labels_and_notes_are_shown(reviews):
    rows = DecisionSheet(reviews).payload()["rows"]
    assert rows[0]["labels"] == {"A": "Olumlu", "B": "Yok"} and rows[0]["notes"] == {"A": "kısa süre", "B": ""}
    assert rows[0]["decision"] == ""  # nothing is suggested
    assert list(rows[1]["options"]) == ["yok", "neg"]  # a failure has no positive counterpart
    assert rows[2]["labels"]["A"] == "İkisi de" and rows[2]["decision"] == "neg,pos"  # typed in Excel
    assert set(RULES) == set(aspect_names())


def test_a_decision_is_written_to_its_own_row(reviews):
    sheet = DecisionSheet(reviews)
    assert sheet.done() == 1
    assert sheet.save("r1|failure", {"decision": "yok"}) == 2
    assert saved(reviews) == ["", "yok", "pos, neg"]


@pytest.mark.parametrize(("item", "decision"), [("r1|failure", "pos"), ("r1|service", ""), ("r9|service", "pos")])
def test_a_wrong_decision_is_not_saved(reviews, item, decision):
    with pytest.raises(ValueError):
        DecisionSheet(reviews).save(item, {"decision": decision})
    assert saved(reviews) == ["", "", "pos, neg"]


def test_product_decisions(products):
    sheet = DecisionSheet(products)
    row = sheet.payload()["rows"][0]
    assert row["labels"] == {"A": "Nötr", "B": "Önerilir"} and row["product"]["name"] == "Marka X"
    assert sheet.save("p1", {"decision": "nötr"}) == 1 and saved(products) == ["nötr"]


def test_missing_file_says_what_to_run(tmp_path):
    with pytest.raises(ValueError, match="collect-labels"):
        DecisionSheet(tmp_path / "uzlasma.csv")
