"""add-candidates: chosen candidates -> rows of the product list. Synthetic data, no network."""

import pandas as pd
import pytest

from greenchoice.collect.additions import candidate_rows, model_code_from_title
from greenchoice.collect.pilot import load_pilot_list
from greenchoice.pipeline import add_candidates, main

TY = "https://www.trendyol.com"


def chosen_row(pid, name, codes, category="washing_machine", brand="Bosch", price=30000.0, count=120):
    return {"product_id": pid, "source": "trendyol", "url": f"{TY}/x/urun-p-{pid[3:]}", "category": category,
            "brand": brand, "name": name, "price_tl": price, "rating_avg": 4.5, "rating_count": count,
            "model_codes": codes}


CHOSEN = pd.DataFrame([
    chosen_row("ty-1", "Bosch WGA25203TR Serie 4 Çamaşır Makinesi", "WGA25203TR"),
    chosen_row("ty-2", "Arçelik 9103 PM Çamaşır Makinesi", "", brand="Arçelik"),
    chosen_row("ty-3", "Samsung RB38T600FSA/TR RB38T600FSATR Buzdolabı", "RB38T600FSA | RB38T600FSATR",
               category="refrigerator", brand="Samsung"),
    chosen_row("ty-4", "LG F4R5009TSWB f4r5009tswb Çamaşır Makinesi", "F4R5009TSWB | f4r5009tswb", brand="LG"),
])
CRAWLED = pd.DataFrame([{"product_id": "ty-1", "energy_class": "A"},
                        {"product_id": "ty-3", "energy_class": None}])


@pytest.mark.parametrize(("codes", "expected"), [
    ("WGA25203TR", ("WGA25203TR", "title")),
    ("", (None, None)),
    (float("nan"), (None, None)),
    ("F4R5009TSWB | f4r5009tswb", ("F4R5009TSWB", "title")),  # same code twice, different case
    ("RB38T600FSA | RB38T600FSATR", (None, None)),            # two different codes: a person decides
])
def test_model_code_is_taken_only_when_the_title_names_exactly_one(codes, expected):
    assert model_code_from_title(codes) == expected


def test_rows_carry_contract_columns_energy_class_and_the_code_source():
    rows, review, report = candidate_rows(CHOSEN, CRAWLED)
    first = rows.iloc[0]
    assert (first["model_code"], first["model_code_source"], first["energy_class"]) == ("WGA25203TR", "title", "A")
    assert first["brand"] == "Bosch" and first["rating_count"] == 120
    assert pd.isna(rows.iloc[1]["model_code"]) and pd.isna(rows.iloc[1]["energy_class"])
    assert review.to_dict("records") == [{
        "product_id": "ty-3", "category": "refrigerator", "name": CHOSEN.iloc[2]["name"],
        "url": CHOSEN.iloc[2]["url"], "candidates": "RB38T600FSA | RB38T600FSATR", "model_code": ""}]
    assert report["model_code"] == {"title": 2, "none": 1, "needs_review": 1}
    assert report["energy_class_from_listing"] == 1


def test_details_fill_capacity_and_warranty_and_failures_are_reported_not_hidden():
    def details(url, category):
        if url.endswith("-p-2"):
            raise ValueError("sayfada schema.org Product verisi yok")
        return {"capacity": 9.0, "warranty_years": 3.0, "warnings": []}

    rows, _, report = candidate_rows(CHOSEN, CRAWLED, details=details)
    assert rows.loc[rows["product_id"] == "ty-1", ["capacity", "warranty_years"]].values.tolist() == [[9.0, 3.0]]
    assert pd.isna(rows.loc[rows["product_id"] == "ty-2", "capacity"]).all()
    assert report["details"] == {"read": 3, "failed": {"ty-2": "sayfada schema.org Product verisi yok"}}


def _files(tmp_path):
    existing = tmp_path / "pilot.csv"
    pd.DataFrame([{"product_id": "ty-900", "source": "trendyol", "url": f"{TY}/a/b-p-900",
                   "category": "refrigerator", "brand": "Bosch", "model_code": "KGN55CWE0N",
                   "name": "Bosch KGN55CWE0N Buzdolabı", "price_tl": "47025", "rating_count": "1197"},
                  {"product_id": "hb-HBC1", "source": "hepsiburada", "url": "https://www.hepsiburada.com/x-pm-HBC1",
                   "category": "washing_machine", "brand": "Beko", "model_code": "",
                   "name": "Beko CMX 10120 Çamaşır Makinesi", "price_tl": "25000", "rating_count": "40"}]
                 ).to_csv(existing, index=False)
    chosen, crawled = tmp_path / "secilen.csv", tmp_path / "adaylar.csv"
    CHOSEN.to_csv(chosen, index=False)
    CRAWLED.to_csv(crawled, index=False)
    return existing, chosen, crawled


def test_new_list_keeps_old_rows_and_passes_the_strict_pilot_loader(tmp_path):
    existing, chosen, crawled = _files(tmp_path)
    out, review = tmp_path / "pilot_v5.csv", tmp_path / "kontrol.csv"
    report = add_candidates(existing, chosen, crawled, out, review)
    table = load_pilot_list(out)
    assert table["product_id"].tolist() == ["ty-900", "hb-HBC1", "ty-1", "ty-2", "ty-3", "ty-4"]
    # the workbook's codes were typed by a person; the loader reads empty text as ""
    assert table["model_code_source"].tolist() == ["manual", "", "title", "", "", "title"]
    assert report["added"] == {"washing_machine": 3, "refrigerator": 1} and report["total"] == 6
    assert pd.read_csv(review)["product_id"].tolist() == ["ty-3"]


def test_a_product_already_in_the_list_is_refused(tmp_path):
    existing, _, crawled = _files(tmp_path)
    chosen = tmp_path / "again.csv"
    pd.DataFrame([chosen_row("ty-900", "Bosch KGN55CWE0N Buzdolabı", "KGN55CWE0N", category="refrigerator")]
                 ).to_csv(chosen, index=False)
    with pytest.raises(ValueError, match="ty-900"):
        add_candidates(existing, chosen, crawled, tmp_path / "out.csv", tmp_path / "r.csv")


def test_existing_output_is_not_overwritten(tmp_path):
    existing, chosen, crawled = _files(tmp_path)
    with pytest.raises(ValueError, match="zaten var"):
        add_candidates(existing, chosen, crawled, existing, tmp_path / "r.csv")


def test_cli_writes_the_new_list(tmp_path, capsys):
    existing, chosen, crawled = _files(tmp_path)
    out = tmp_path / "pilot_v5.csv"
    main(["add-candidates", "--existing", str(existing), "--chosen", str(chosen), "--crawled", str(crawled),
          "--out", str(out), "--review", str(tmp_path / "kontrol.csv")])
    assert '"total": 6' in capsys.readouterr().out and len(pd.read_csv(out)) == 6
