"""Coverage line, prompt assembly and the honesty rules of the assistant (decision 25).

Synthetic rows only; no network.
"""

import math
import re

import pandas as pd

from greenchoice.chat.answer import (
    SYSTEM,
    context_products,
    context_table,
    coverage_line,
    extremes_line,
    prompt_for,
)

NAN = math.nan


def frame(rows: list[dict]) -> pd.DataFrame:
    base = {"brand": "Marka", "model_code": "M1", "price_tl": 20000.0, "energy_class": "A", "capacity": 400.0,
            "noise_db": 38.0, "score": 70.0, "label": "Önerilir", "rating_avg": 4.5, "review_rating_avg": NAN,
            "rating_count": 100.0, "n_reviews": 10.0, "tco_tl": 50000.0}
    return pd.DataFrame([{**base, "product_id": f"p{i}", "name": f"Ürün {i}", **row} for i, row in enumerate(rows)])


def test_coverage_counts_known_values_and_names_only_columns_with_gaps():
    df = frame([{}, {"noise_db": NAN, "tco_tl": NAN}, {"noise_db": NAN}, {"capacity": NAN}])
    line = coverage_line(df)
    assert line == ("Known values (of 4 products): capacity 3, noise_db 2, lifetime_cost_tl 3. "
                    "Every other column is known for all 4.")


def test_coverage_uses_the_review_rating_when_the_shop_rating_is_missing():
    df = frame([{"rating_avg": NAN, "review_rating_avg": 4.0}, {"rating_avg": NAN}])
    assert coverage_line(df).startswith("Known values (of 2 products): rating 1. ")


def test_coverage_with_no_gaps_says_so():
    assert coverage_line(frame([{}, {}])) == "Known values (of 2 products): every column is known for all 2."


def test_coverage_agrees_with_the_dashes_in_the_table():
    df = frame([{"noise_db": NAN}, {"noise_db": NAN, "energy_class": None}, {}])
    rows = context_table(df).splitlines()
    header = [c.strip() for c in rows[0].split("|")]
    known = sum(1 for r in rows[1:] if r.split(" | ")[header.index("noise_db")] != "-")
    assert re.search(rf"noise_db {known}[,.]", coverage_line(df)) and known == 1


def test_prompt_for_puts_coverage_before_the_table_and_returns_the_allowed_ids():
    df = frame([{}, {"noise_db": NAN}])
    system, user, allowed = prompt_for(df, "en sessiz hangisi?", "en", "Buzdolabı")
    assert "English" in system
    assert user.startswith("Category: Buzdolabı\n")
    assert user.index("Known values (of 2 products): noise_db 1") < user.index("id | product")
    assert user.rstrip().endswith("en sessiz hangisi?")
    assert allowed == set(context_products(df, "en sessiz hangisi?")["product_id"]) == {"p0", "p1"}


def test_prompt_for_without_a_category_has_no_category_line():
    _, user, _ = prompt_for(frame([{}]), "merhaba", "tr", None)
    assert user.startswith("Known values")


def test_rules_ask_for_coverage_ties_and_a_polite_off_topic_answer():
    rules = SYSTEM.lower()
    assert "known values" in rules and "for how many products" in rules  # coverage
    assert "counts in digits" in rules  # eval-chat looks for the counts as numbers
    assert "share the deciding value" in rules and "how many" in rules  # ties
    assert "not about" in rules and "example question" in rules  # off-topic


def test_descriptive_words_do_not_reorder_the_table():
    # 19.12.2026 eval-chat: "çamaşır", "makinesi", "sınıfı" counted as product names, so the best
    # class A washer under 20,000 TL sat on row 36 and the model picked from rows 8-10.
    df = frame([{"score": 90.0, "name": "Marka KX100 Çamaşır Makinesi"},
                {"score": 70.0, "name": "Marka KY200 Çamaşır Makinesi A Enerji Sınıfı"},
                {"score": 80.0, "name": "Marka KZ300 Çamaşır Makinesi 9 kg 1000 Devir"}])
    picked = context_products(df, "20.000 TL altında A sınıfı bir çamaşır makinesi önerir misin? 1000 devir")
    assert list(picked["product_id"]) == ["p0", "p2", "p1"]


def test_brands_and_model_codes_bring_their_products_first_in_score_order():
    df = frame([{"brand": "Beko", "score": 95.0, "name": "Beko Çamaşır Makinesi"},
                {"brand": "Bosch", "score": 60.0, "name": "Bosch Serie 4 Çamaşır Makinesi", "model_code": "WGA242X3TR"},
                {"brand": "Samsung", "score": 70.0, "name": "Samsung WW90T4040CE Çamaşır Makinesi", "model_code": None},
                {"brand": "Vestel", "score": 80.0, "name": "Vestel Çamaşır Makinesi"}])
    assert list(context_products(df, "Samsung mu Bosch mu?")["product_id"]) == ["p2", "p1", "p0", "p3"]
    assert context_products(df, "WGA242X3TR nasıl?").iloc[0]["product_id"] == "p1"
    # a model code that is only in the name (model_code missing) still counts
    assert context_products(df, "ww90t4040ce sessiz mi?").iloc[0]["product_id"] == "p2"


def test_rules_tell_the_table_order_brand_limits_and_keep_the_reply_language():
    rules = SYSTEM.lower()
    assert "best score first" in rules and "best-scored" in rules
    assert "only products of those brands" in rules
    # 19.12.2026: the model copied a quoted English example into a Turkish reply; no quoted phrase now
    assert "in the reply language" in rules and '"among' not in rules


def test_extremes_line_gives_lowest_and_highest_with_how_many_share_them():
    df = frame([{"noise_db": 35.0, "price_tl": 9000.0}, {"noise_db": 35.0, "price_tl": 12000.0},
                {"noise_db": 38.0, "price_tl": 12000.0}, {"noise_db": NAN, "price_tl": 12000.0}])
    line = extremes_line(df)
    assert line.startswith("Lowest and highest known values (how many products have it):")
    assert "price_tl 9000 (1) / 12000 (3)" in line and "noise_db 35 (2) / 38 (1)" in line
    assert "energy_class" not in line and "label" not in line  # letters, not numbers


def test_extremes_count_ties_on_the_values_the_table_shows():
    df = frame([{"score": 70.04}, {"score": 70.01}, {"score": 60.0}])  # both print as 70.0
    assert "score 60.0 (1) / 70.0 (2)" in extremes_line(df)


def test_prompt_gives_the_extremes_line_after_the_coverage_line():
    _, user, _ = prompt_for(frame([{"noise_db": 35.0}, {}]), "en sessiz?", "tr", None)
    assert user.index("Known values") < user.index("Lowest and highest") < user.index("id | product")


def test_rules_point_ties_to_the_extremes_line():
    assert "lowest and highest" in SYSTEM.lower()
