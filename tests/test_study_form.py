"""The study as a Google Form: the same tasks as the local screen, and answers that fit the analysis."""

import csv
import json

import pytest
from test_study import make_tables

from greenchoice.study import COLUMNS, GROUPS, build_study, task_order, write_study
from greenchoice.study_analysis import analyse, read_results
from greenchoice.study_form import (
    CONSENT,
    FORM_ITEMS,
    MONTHS,
    blocks,
    import_answers,
    numbered,
    pictures,
    script,
    short_study,
)


@pytest.fixture(scope="module")
def full():
    return build_study(*make_tables(), seed=1)


@pytest.fixture(scope="module")
def study(full):
    return short_study(full)


def questions(pages):
    return [q for page in pages for q in page["items"] if q["type"] != "image"]


def row(study, group, **changes):
    """One person's CSV line: every reason right, statements 4 with and 2 without explanations."""
    pairs = {p["id"]: p for p in study["pairs"]}
    mine = []
    for part in task_order(study, group):
        level = "4" if part["condition"] == "A" else "2"
        for pair_id in part["pairs"]:
            mine += ["Ürün Y", study["criteria"][pairs[pair_id]["correct"]]]
        mine += [level] * len(FORM_ITEMS)
    cells = ["2026/12/30 10:00", CONSENT, "25–34", "Evet", MONTHS[group]]
    for g in GROUPS:
        cells += mine if g == changes.get("filled", group) else [""] * len(mine)
    return cells + ["Skor ve açıklama", "tablo\nuzundu"]


def save(study, folder, rows, titles=None):
    path = folder / "indirilen.csv"
    header = ["Zaman damgası", *(titles or [q["title"] for b in blocks(study) for q in questions(b)])]
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows([header, *rows])
    return path


def test_each_group_sees_its_own_order_and_every_picture_exists(study):
    form, drawn = blocks(study), pictures(study)
    assert len(form) == 6
    for group in GROUPS:
        shown = [q["picture"] for page in form[group] for q in page["items"] if q["type"] == "image"]
        assert shown == [f"{part['condition']}_{p}" for part in task_order(study, group) for p in part["pairs"]]
        assert set(shown) <= set(drawn) and len(questions(form[group])) == 4 * 2 + 2 * len(FORM_ITEMS)


def test_everyone_sees_eight_numbered_pages(study):
    form = numbered(blocks(study))
    for group in GROUPS:
        seen = [page["title"].split(":")[0] for block in (form[group], form[-1]) for page in block]
        assert seen == [f"Sayfa {n} / 8" for n in range(2, 9)]


def test_only_condition_a_shows_the_reasons(study):
    drawn = pictures(study)
    for pair in study["pairs"]:
        assert "Kriter" in drawn[f"A_{pair['id']}"] and "Açıklama." in drawn[f"A_{pair['id']}"]
        assert "Kriter" not in drawn[f"S_{pair['id']}"] and "Açıklama." not in drawn[f"S_{pair['id']}"]


def test_the_script_does_not_hold_the_answers(study):
    text = script(study, {"S_C1": b"png"})
    assert "correct" not in text and "__" not in text.replace("__proto__", "")
    assert json.dumps(CONSENT, ensure_ascii=False) in text


def test_answers_reach_the_analysis(full, study, tmp_path):
    write_study(full, tmp_path / "s")
    report = import_answers(tmp_path / "s", save(study, tmp_path, [row(study, g) for g in (1, 2, 3, 4, 1)]))
    assert report["participants"] == 5 and report["groups"] == {1: 2, 2: 1, 3: 1, 4: 1}
    rows = read_results(tmp_path / "s")
    assert list(rows.columns) == COLUMNS and len(rows) == 20 and set(rows["anlama_dogru"]) == {1}
    second = {p["id"]: p["products"][1]["id"] for p in study["pairs"]}
    assert (rows["secim"] == rows["cift_id"].map(second)).all()
    assert set(rows["acik_1"]) == {"tablo uzundu"}
    result = analyse(rows)
    assert set(result["measures"]) == {"anlama", *FORM_ITEMS}  # nothing is reported that was not asked
    assert (result["measures"]["K1"]["S"]["median"], result["measures"]["K1"]["A"]["median"]) == (2, 4)
    (tmp_path / "s" / "sonuclar_A.csv").write_bytes((tmp_path / "s" / "sonuclar_F.csv").read_bytes())
    with pytest.raises(ValueError, match="birlikte analiz edilmez"):
        read_results(tmp_path / "s")


def test_changed_or_mixed_answers_are_refused(full, study, tmp_path):
    write_study(full, tmp_path / "s")
    titles = [q["title"] for b in blocks(study) for q in questions(b)]
    with pytest.raises(ValueError, match="sütunları"):
        import_answers(tmp_path / "s", save(study, tmp_path, [row(study, 1)], [*titles[:-1], "Başka soru"]))
    with pytest.raises(ValueError, match="tek bir gruba"):
        import_answers(tmp_path / "s", save(study, tmp_path, [row(study, 1, filled=2)]))
    with pytest.raises(ValueError, match="cevap yok"):
        import_answers(tmp_path / "s", save(study, tmp_path, []))
    assert not (tmp_path / "s" / "sonuclar_F.csv").exists()
