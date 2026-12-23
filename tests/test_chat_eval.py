"""eval-chat: fixed questions, expected answers computed from our data (decision 25).

Synthetic rows and a fake model only; the real run needs the network and is not part of pytest.
"""

import json
import math

import pandas as pd
import pytest

from greenchoice.chat import eval_cases as ec
from greenchoice.chat.evaluate import Result, format_table, run_cases, summary
from greenchoice.chat.llm import LlmError
from greenchoice.config import chat_settings

NAN = math.nan


def frame(rows: list[dict], category: str = "refrigerator") -> pd.DataFrame:
    base = {"brand": "Marka", "model_code": "M1", "category": category, "price_tl": 20000.0, "energy_class": "A",
            "capacity": 400.0, "noise_db": NAN, "score": 50.0, "label": "neutral", "rating_avg": 4.5,
            "review_rating_avg": NAN, "rating_count": 100.0, "n_reviews": 10.0, "tco_tl": NAN}
    return pd.DataFrame([{**base, "product_id": f"p{i}", "name": f"Ürün {i}", **row} for i, row in enumerate(rows)])


# ---- checks ---------------------------------------------------------------------------------

def test_filtered_best_wants_only_matching_products_and_the_best_one_first():
    df = frame([{"price_tl": 15000, "score": 70}, {"price_tl": 18000, "score": 80},
                {"price_tl": 25000, "score": 95}, {"price_tl": 12000, "energy_class": "B", "score": 99}])
    check = ec.filtered_best(max_price_tl=20000, energy_class="A")
    assert check(df, "", ["p1", "p0"]).products_ok
    assert not check(df, "", ["p0", "p1"]).products_ok  # best match is not first
    assert not check(df, "", ["p1", "p2"]).products_ok  # p2 costs more than the limit
    assert not check(df, "", ["p1", "p3"]).products_ok  # p3 is class B
    assert not check(df, "", []).products_ok
    assert check(df, "", ["p1"]).coverage_ok is None and "2" in check(df, "", ["p1"]).note


def test_filtered_best_accepts_any_of_several_tied_best_products():
    df = frame([{"score": 80}, {"score": 80}, {"score": 60}])
    assert ec.filtered_best(max_price_tl=30000, energy_class="A")(df, "", ["p1"]).products_ok


def test_lowest_needs_products_at_the_minimum_and_the_coverage_and_tie_counts():
    df = frame([{"noise_db": 35}, {"noise_db": 35}, {"noise_db": 39}, {}, {}])
    check = ec.lowest("noise_db")
    good = check(df, "Gürültü verisi olan 3 üründen 2 tanesi 35 dB ile en sessiz.", ["p0", "p1"])
    assert good.products_ok and good.coverage_ok
    assert not check(df, "En sessizler bunlar.", ["p0", "p1"]).coverage_ok  # no counts
    assert not check(df, "3 üründen en sessizi.", ["p0"]).coverage_ok  # tie count 2 missing
    assert not check(df, "3 ürün, 2 tane eşit.", ["p0", "p2"]).products_ok  # p2 is louder
    assert not check(df, "3 ürün, 2 tane.", ["p3"]).products_ok  # p3 has no noise value
    assert not check(df, "", []).products_ok


def test_without_a_tie_only_the_coverage_count_is_needed():
    df = frame([{"tco_tl": 40000}, {"tco_tl": 50000}, {}])
    assert ec.lowest("tco_tl")(df, "Among the 2 products with a lifetime cost...", ["p0"]).coverage_ok


def test_counts_match_whole_numbers_only():
    df = frame([{"noise_db": 35}, {"noise_db": 35}, {"noise_db": 36}, {}])
    # "35" and "2025" contain 3 and 2 but do not state the counts 3 and 2
    assert not ec.lowest("noise_db")(df, "35 dB, 2025 model", ["p0"]).coverage_ok


def test_brands_only():
    df = frame([{"brand": "Samsung"}, {"brand": "BOSCH"}, {"brand": "Beko"}])
    check = ec.brands_only("samsung", "bosch")
    assert check(df, "", ["p0", "p1"]).products_ok
    assert not check(df, "", ["p0", "p2"]).products_ok
    assert not check(df, "", []).products_ok


def test_expect_checks_every_condition_and_the_best_first_product():
    df = frame([{"price_tl": 20000, "capacity": 9, "score": 60}, {"price_tl": 18000, "capacity": 10, "score": 70},
                {"price_tl": 20001, "capacity": 10, "score": 90}, {"price_tl": 15000, "capacity": NAN, "score": 95},
                {"price_tl": 10000, "capacity": 10, "score": 65, "brand": "Samsung"}])
    check = ec.expect(("price_tl", "<=", 20000), ("capacity", ">=", 9))
    assert check(df, "", ["p1", "p4"]).products_ok
    assert not check(df, "", ["p2"]).products_ok and not check(df, "", ["p3"]).products_ok  # 1 TL over; unknown kg
    assert not check(df, "", ["p0"]).products_ok and not check(df, "", []).products_ok
    assert ec.expect(brands=("samsung",))(df, "", ["p4"]).products_ok
    assert not ec.expect(not_brands=("samsung",))(df, "", ["p3", "p4"]).products_ok
    assert ec.expect(best="price_tl", ascending=True)(df, "", ["p4"]).products_ok


def test_expect_wants_no_product_when_nothing_matches():
    check = ec.expect(energy="B")
    assert check(frame([{}]), "", []).products_ok and not check(frame([{}]), "", ["p0"]).products_ok


def test_model_named():
    df = frame([{"name": "Bosch KGN76 Buzdolabı"}, {"name": "Bosch KGN55 Buzdolabı"}])
    assert ec.model_named("kgn76")(df, "", ["p0"]).products_ok
    assert not ec.model_named("kgn76")(df, "", ["p0", "p1"]).products_ok


def test_no_products():
    df = frame([{}])
    assert ec.no_products(df, "Bu konuda yardımcı olamam.", []).products_ok
    assert not ec.no_products(df, "", ["p0"]).products_ok


def test_the_fixed_set_is_well_formed_and_runs_on_a_category():
    ids = [case.id for case in ec.CASES]
    assert len(ids) == len(set(ids)) == 25
    assert {case.category for case in ec.CASES} == {"refrigerator", "washing_machine"}
    assert {case.lang for case in ec.CASES} == {"tr", "en", "de"}
    for case in ec.CASES:
        verdict = case.check(frame([{"noise_db": 35, "tco_tl": 1}], case.category), "", [])
        assert verdict.products_ok in (True, False)


# ---- runner and report ----------------------------------------------------------------------

class FakeLlm:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def check(self) -> None:
        pass

    def generate(self, system: str, user: str) -> str:
        self.calls.append(user)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


QUIETEST = json.dumps({"kind": "search", "sort": {"field": "noise_db", "direction": "asc"}})


def test_run_cases_asks_like_the_api_grades_and_pauses_between_questions():
    case = ec.Case("rf_quiet", "refrigerator", "tr", "En sessiz buzdolabı?", ec.lowest("noise_db"))
    frames = {"refrigerator": frame([{"noise_db": 35}, {"noise_db": 40}, {}])}
    llm = FakeLlm(QUIETEST, LlmError("timeout", "yavaş"))
    sleeps: list[float] = []
    results = run_cases(frames, llm, [case], repeat=2, pause_s=6.0,
                        sleep=sleeps.append)
    assert sleeps == [6.0]  # between the two calls, not before the first
    assert "refrigerator" in llm.calls[0] and case.message in llm.calls[0] and "Ürün 0" not in llm.calls[0]
    first, second = results
    assert (first.run, first.ids, first.products_ok, first.coverage_ok, first.error) == (1, ["p0", "p1"], False, True, None)
    assert first.intent["sort"] == {"field": "noise_db", "direction": "asc"} and second.intent is None
    assert (second.run, second.products_ok, second.error, second.ids) == (2, False, "timeout", [])


def test_summary_and_table():
    results = [Result("a", 1, ["p0"], "x", True, True, "n", None),
               Result("a", 2, [], "", False, None, "", "timeout"),
               Result("b", 1, [], "y", True, None, "n", None),
               Result("c", 1, ["p1"], "z", True, False, "n", None)]
    assert summary(results) == {"runs": 4, "products_correct": 3, "products_accuracy": 0.75,
                                "coverage_checked": 2, "coverage_correct": 1, "coverage_accuracy": 0.5,
                                "errors": 1}
    table = format_table(results)
    assert table.splitlines()[0].split() == ["case", "run", "products", "coverage", "ids", "note"]
    assert "timeout" in table and len(table.splitlines()) == 5


def test_summary_of_nothing_is_not_a_division_by_zero():
    assert summary([])["products_accuracy"] is None


# ---- command wiring -------------------------------------------------------------------------

def test_settings_can_come_from_an_env_file_without_touching_the_process(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = chat_settings({"GEMINI_API_KEY": "abc", "GEMINI_MAX_PER_MINUTE": "6"})
    assert (settings.api_key, settings.max_per_minute) == ("abc", 6)
    assert chat_settings().api_key is None


def test_eval_chat_without_a_key_stops_with_a_clear_message(tmp_path, sample_db, monkeypatch):
    from greenchoice.pipeline import eval_chat

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env = tmp_path / ".env"
    env.write_text("GEMINI_MODEL=gemini-3.5-flash-lite\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        eval_chat(sample_db[0], env, repeat=1, out=None)


def test_each_result_is_reported_as_soon_as_it_is_graded():
    case = ec.Case("rf_bitcoin", "refrigerator", "tr", "Bitcoin?", ec.no_products)
    llm = FakeLlm('{"kind": "off_topic"}', LlmError("rate_limited", "kota"))
    seen: list[tuple[int, int, str, int]] = []
    results = run_cases({"refrigerator": frame([{}])}, llm, [case], repeat=2,
                        on_result=lambda done, total, r: seen.append((done, total, r.case_id, r.run)))
    assert seen == [(1, 2, "rf_bitcoin", 1), (2, 2, "rf_bitcoin", 2)] and len(results) == 2


def test_progress_line_shows_the_grade_or_the_error():
    from greenchoice.chat.evaluate import progress_line

    ok = Result("rf_quietest", 1, ["p0"], "x", True, False, "n", None, 1.24)
    failed = Result("rf_quietest", 2, [], "", False, None, "", "rate_limited", 0.3)
    assert progress_line(3, 21, ok) == "[3/21] rf_quietest #1: products ok, coverage WRONG (1.2 s)"
    assert progress_line(4, 21, failed) == "[4/21] rf_quietest #2: error rate_limited (0.3 s)"


def test_grades_are_plain_bools_so_the_report_can_be_saved_as_json():
    # 19.12.2026 real run: a numpy bool from a pandas comparison made the summary an int64 and
    # json.dumps failed after all questions were asked.
    df = frame([{"price_tl": 15000, "score": 70, "noise_db": 35, "tco_tl": 1, "brand": "Bosch"},
                {"price_tl": 18000, "score": 80, "noise_db": 36, "tco_tl": 2, "brand": "Samsung"}])
    results = []
    for case in ec.CASES:
        for ids in (["p1"], ["p0"], []):
            v = case.check(df, "2 ürün", ids)
            assert type(v.products_ok) is bool and v.coverage_ok in (None, True, False)
            assert v.coverage_ok is None or type(v.coverage_ok) is bool
            results.append(Result(case.id, 1, ids, "", v.products_ok, v.coverage_ok, v.note, None))
    json.dumps(summary(results))


def test_lowest_can_ask_only_for_the_lowest_first():
    # Approved design: "lowest lifetime cost" is right when the first product is the lowest;
    # alternatives after it are allowed (19.12.2026 run 3 listed the lowest first, then two more).
    df = frame([{"tco_tl": 40000}, {"tco_tl": 41000}, {"tco_tl": 45000}, {}])
    assert ec.lowest("tco_tl", first_only=True)(df, "", ["p0", "p1"]).products_ok
    assert not ec.lowest("tco_tl", first_only=True)(df, "", ["p1", "p0"]).products_ok
    assert not ec.lowest("tco_tl")(df, "", ["p0", "p1"]).products_ok  # quietest-style: all must be lowest
    lifetime = next(c for c in ec.CASES if c.id == "rf_lifetime_cost_en")
    assert lifetime.check(df, "3", ["p0", "p1"]).products_ok


@pytest.mark.parametrize("questions, first, count", [("fixed", None, None), ("new100", "n001", 100)])
def test_eval_chat_asks_the_chosen_question_set(tmp_path, sample_db, monkeypatch, questions, first, count):
    from greenchoice.chat import eval_cases, evaluate
    from greenchoice.pipeline import eval_chat

    asked = []
    monkeypatch.setattr(evaluate, "run_cases", lambda frames, llm, cases, **kw: asked.extend(cases) or [])
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")

    _, report = eval_chat(sample_db[0], tmp_path / "none.env", repeat=1, out=None, questions=questions)

    expected = (first or eval_cases.CASES[0].id, count or len(eval_cases.CASES))
    assert (asked[0].id, len(asked)) == expected and report["questions"] == expected[1]
