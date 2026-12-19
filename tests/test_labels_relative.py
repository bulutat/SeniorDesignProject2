"""Relative labels and the low-data rule (decision 26)."""

import pandas as pd
import pytest

from greenchoice.scoring.weighted import WeightedScorer, is_low_data


def crit(values, n_reviews, category="refrigerator"):
    names = WeightedScorer().cfg["categories"][category]["weights"]
    return pd.DataFrame({"product_id": [f"{category}-{i}" for i in range(len(values))],
                         "category": category, "n_reviews": n_reviews,
                         **{f"c_{k}": values for k in names}})


def labels(df):
    return WeightedScorer().score(df)["label"].tolist()


def test_best_and_worst_quarter_of_the_category_get_a_verdict():
    got = labels(crit([0.60, 0.61, 0.62, 0.63, 0.64, 0.65, 0.66, 0.67], 20))
    assert got == ["not_recommended"] * 2 + ["neutral"] * 4 + ["recommended"] * 2


def test_each_category_is_ranked_on_its_own():
    both = pd.concat([crit([0.1, 0.2, 0.3, 0.4], 20),
                      crit([0.6, 0.7, 0.8, 0.9], 20, "washing_machine")], ignore_index=True)
    once = ["not_recommended", "neutral", "neutral", "recommended"]
    assert labels(both) == once * 2


def test_products_with_few_reviews_get_no_verdict():
    got = labels(crit([0.1, 0.2, 0.3, 0.4], [4, 20, 20, 0]))
    assert got == ["neutral"] * 4


def test_equal_scores_are_all_neutral():
    assert labels(crit([0.5, 0.5, 0.5, 0.5], 20)) == ["neutral"] * 4


@pytest.mark.parametrize(("n", "low"), [(None, True), (float("nan"), True), (0, True), (4, True), (5, False)])
def test_low_data_limit(n, low):
    assert is_low_data(n) is low


def test_score_itself_does_not_depend_on_the_number_of_reviews():
    a = WeightedScorer().score(crit([0.1, 0.9], 0))["score"].tolist()
    assert a == WeightedScorer().score(crit([0.1, 0.9], 50))["score"].tolist()
