"""Label rule analysis (decision 26). Products and reviews are invented."""

import numpy as np
import pandas as pd
import pytest

from greenchoice.config import categories_config
from greenchoice.scoring.label_rule import (
    low_data_share,
    review_count_effect,
    review_stability,
    share_stability,
    with_rule,
)


def features(n=40, seed=1):
    rng = np.random.default_rng(seed)
    pos = np.arange(n) % 8
    return pd.DataFrame({
        "product_id": [f"p{i}" for i in range(n)], "category": "refrigerator",
        "price_tl": rng.uniform(15000, 60000, n), "energy_class": rng.choice(list("CDEF"), n),
        "energy_kwh_per_year": rng.uniform(150, 400, n), "energy_kwh_per_100_cycles": np.nan,
        "water_l_per_cycle": np.nan, "rating_avg": rng.uniform(3.5, 5, n), "rating_count": 50,
        "n_reviews": 40, "review_rating_avg": 4.5, "durability_score": pos / (pos + 2), "service_issue_rate": 0.0,
    })


def reviews_for(table):
    """Forty reviews a product; as many of them praise durability as its durability_score says."""
    rows, aspects = [], []
    for i, pid in enumerate(table["product_id"]):
        for k in range(40):
            rows.append({"review_id": f"{pid}-{k}", "product_id": pid})
            if k < i % 8:
                aspects.append({"review_id": f"{pid}-{k}", "aspect": "durability", "polarity": "pos"})
    return pd.DataFrame(rows), pd.DataFrame(aspects)


def test_with_rule_changes_a_copy_only():
    cfg = categories_config()
    before = dict(cfg["defaults"]["label_shares"])
    changed = with_rule(cfg, share=0.4, min_reviews=9)
    assert changed["defaults"]["label_shares"] == {"recommended": 0.4, "not_recommended": 0.4}
    assert changed["defaults"]["min_reviews_for_label"] == 9
    assert cfg["defaults"]["label_shares"] == before


def test_larger_groups_judge_more_products_and_leave_a_smaller_gap():
    table = share_stability(features(), shares=(0.1, 0.4)).set_index("share")
    assert table.loc[0.4, "judged"] > table.loc[0.1, "judged"]
    assert table.loc[0.4, "score_gap"] < table.loc[0.1, "score_gap"]
    assert table["kept_mean"].between(0, 1).all() and (table["kept_worst"] <= table["kept_mean"]).all()


def test_all_reviews_give_the_label_back_and_few_reviews_score_lower():
    table = features()
    out = review_stability(table, *reviews_for(table), counts=(5, 40), draws=50).set_index("reviews")
    assert out.loc[40, "same_label"] == 1 and out.loc[40, "score_shift"] == 0
    assert out.loc[5, "same_label"] < 1 and out.loc[5, "score_shift"] < 0  # only praise: fewer reviews, less of it


def test_products_below_enough_reviews_are_not_used():
    table = features()
    with pytest.raises(ValueError, match="100"):
        review_stability(table, *reviews_for(table), enough=100)


def test_low_data_share_counts_products_under_each_limit():
    table = features(4).assign(n_reviews=[0, 4, 5, 12])
    got = low_data_share(table, counts=(5, 10)).set_index("min_reviews")["no_verdict"]
    assert got.to_dict() == {5: 2, 10: 3}


def test_review_count_effect_is_a_rank_correlation_per_category():
    table = features().assign(n_reviews=lambda d: (100 * d["durability_score"]).astype(int))
    row = review_count_effect(table).iloc[0]
    assert row["with_durability"] == pytest.approx(1.0) and 0 < row["with_score"] <= 1
