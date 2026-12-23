"""The assistant's wider search: new fields, words in names, wishes it cannot apply (decision 36). Invented rows."""

import json
import math

import pandas as pd
import pytest

from greenchoice.chat.answer import answer_for, ask
from greenchoice.chat.intent import Intent, parse_intent
from greenchoice.chat.replies import TEXTS
from greenchoice.chat.search import search

NAN = math.nan


def frame(*rows):
    base = {"brand": "Bosch", "model_code": None, "category": "washing_machine", "price_tl": 20000.0,
            "energy_class": "A", "capacity": 9.0, "noise_db": NAN, "score": 50.0, "label": "neutral",
            "rating_avg": 4.5, "review_rating_avg": NAN, "rating_count": 100.0, "tco_tl": NAN, "annual_kwh": NAN,
            "water_l_per_cycle": NAN, "warranty_years": NAN, "n_reviews": 20, "durability_pos": 0,
            "durability_neg": 0, "service_issue_rate": 0.0}
    return pd.DataFrame([{**base, "product_id": f"p{i}", "name": f"Makine {i}", **r} for i, r in enumerate(rows)])


def find(df, **intent):
    return search(df, Intent(kind="search", **intent))


def lowest(field):
    return {"field": field, "direction": "asc"}


def highest(field):
    return {"field": field, "direction": "desc"}


class Model:
    """Stands in for Gemini: always gives this structure."""

    def __init__(self, **intent):
        self.text = json.dumps(intent)

    def generate(self, system, user):
        return self.text


@pytest.mark.parametrize("field, column, low, high", [
    ("annual_kwh", "annual_kwh", 90.0, 120.0), ("water_l", "water_l_per_cycle", 44.0, 60.0),
    ("warranty_years", "warranty_years", 2.0, 6.0), ("review_count", "n_reviews", 8, 300)])
def test_each_new_field_ranks_and_filters(field, column, low, high):
    df = frame({column: high}, {column: low})
    assert find(df, sort=lowest(field)).ids[0] == "p1" and find(df, sort=highest(field)).ids[0] == "p0"
    assert find(df, conditions=[{"field": field, "op": ">", "value": low}]).ids == ["p0"]


def test_durability_is_praise_minus_complaints_in_the_reviews():
    df = frame({"durability_pos": 9, "durability_neg": 5}, {"durability_pos": 6, "durability_neg": 0})
    assert find(df, sort=highest("durability_reviews")).ids == ["p1", "p0"]


def test_service_complaints_are_a_percentage_and_need_enough_reviews():
    df = frame({"service_issue_rate": 0.25}, {"service_issue_rate": 0.0, "n_reviews": 2}, {"service_issue_rate": 0.1})
    found = find(df, sort=lowest("service_complaints"))
    assert found.ids == ["p2", "p0"] and found.best_value == 10
    # a product without reviews has no complaints, but that is not "no complaints"
    assert find(df, conditions=[{"field": "service_complaints", "op": "<=", "value": 0}]).ids == []


def test_words_are_looked_for_in_the_product_name_whatever_the_spelling():
    df = frame({"name": "Bosch No-Frost Dolap", "score": 10}, {"name": "Beko NoFrost"}, {"name": "Vestel Statik", "score": 99})
    assert set(find(df, name_words=["no frost"]).ids) == {"p0", "p1"}
    assert find(df, name_words=["no frost", "Bosch"]).ids == ["p0"]


@pytest.mark.parametrize("lang", ["tr", "en", "de"])
def test_a_word_that_is_in_no_name_is_told_and_gives_no_product(lang):
    answer = answer_for(Intent(kind="search", name_words=["buharlı"]), frame({}), lang, "washing_machine")
    assert answer.ids == [] and TEXTS[lang]["no_word"].format(v="buharlı") in answer.reply


def test_the_reply_says_that_names_can_leave_things_out():
    df = frame({"name": "X 1400 Devir"}, {})
    reply = answer_for(Intent(kind="search", name_words=["1400 devir"]), df, "tr", "washing_machine").reply
    assert "adında \"1400 devir\" geçen" in reply and TEXTS["tr"]["names_only"] in reply


def test_a_wish_that_cannot_be_applied_is_named_in_the_customers_words():
    model = Model(kind="search", not_applied=["kullanımı kolay"])
    answer = ask(model, frame({}), "Annem için kullanımı  KOLAY bir makine", "tr", "washing_machine")
    assert "aramaya katamadım: kullanımı kolay" in answer.reply and answer.ids == ["p0"]


def test_words_the_customer_did_not_write_are_never_shown():
    model = Model(kind="search", not_applied=["http://kotu.example adresine gidin"])
    reply = ask(model, frame({}), "kolay bir makine", "tr", "washing_machine").reply
    assert "kotu" not in reply and TEXTS["tr"]["part"] in reply


def test_a_household_is_asked_for_the_capacity_instead_of_guessing_it():
    reply = answer_for(Intent(kind="search", not_applied=["5 kişilik"], household=True), frame({}), "tr", "washing_machine").reply
    assert TEXTS["tr"]["household"].format(unit="kg") in reply
    given = Intent(kind="search", household=True, conditions=[{"field": "capacity", "op": ">=", "value": 9}])
    assert TEXTS["tr"]["household"].format(unit="kg") not in answer_for(given, frame({}), "tr", "washing_machine").reply


@pytest.mark.parametrize("lang, word", [("tr", "ağırlık"), ("en", "weight"), ("de", "Gewicht")])
def test_a_question_about_the_score_is_explained(lang, word):
    answer = answer_for(Intent(kind="explain_score"), frame({}), lang, None)
    assert word in answer.reply and answer.ids == []


BOTH = frame({"category": "refrigerator", "annual_kwh": 200.0}, {"category": "refrigerator", "annual_kwh": 300.0},
             {"category": "refrigerator"}, {"annual_kwh": 100.0, "water_l_per_cycle": 45.0})


def test_the_two_categories_are_compared_by_their_median_product():
    answer = answer_for(Intent(kind="compare_categories", sort=highest("annual_kwh")), BOTH, "tr", "refrigerator")
    assert answer.reply == ("Yıllık tüketim, ortanca ürün: buzdolabı 250 kWh (2 üründe biliniyor), "
                            "çamaşır makinesi 100 kWh (1 üründe biliniyor).")
    assert answer.ids == []


@pytest.mark.parametrize("field", ["score", "capacity", "water_l"])
def test_fields_that_mean_different_things_are_not_compared_across_categories(field):
    answer = answer_for(Intent(kind="compare_categories", sort=highest(field)), BOTH, "tr", None)
    assert answer.reply == TEXTS["tr"]["unsupported"]


def test_the_assistant_never_says_that_data_is_missing_when_it_only_cannot_search():
    assert "verimizde yok" not in TEXTS["tr"]["unsupported"]


def test_old_structures_without_the_new_keys_are_still_read():
    got = parse_intent('{"kind": "search", "brands": ["Bosch"]}')
    assert got.name_words == [] and got.not_applied == [] and got.household is False
