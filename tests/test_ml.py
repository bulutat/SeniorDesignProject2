"""Trained scorers and SHAP. Products and labels are invented; the labels follow a known rule."""

import numpy as np
import pandas as pd
import pytest

from greenchoice.config import categories_config, criteria_ids
from greenchoice.explain.templates import build_explanations
from greenchoice.scoring.ml import (
    build_models,
    compare_models,
    fit,
    model_inputs,
    shap_table,
    train_scorer,
    verdict,
)
from greenchoice.scoring.weighted import WeightedScorer


def make_data(n=60, seed=0):
    rng = np.random.default_rng(seed)
    parts = []
    for category, level in (("refrigerator", 0.3), ("washing_machine", 0.6)):
        part = pd.DataFrame(level + 0.3 * rng.random((n, 6)), columns=[f"c_{c}" for c in criteria_ids()])
        parts.append(part.assign(product_id=[f"{category[0]}{i}" for i in range(n)], category=category,
                                 n_reviews=20))
    features = pd.concat(parts, ignore_index=True)
    scores = WeightedScorer().score(features)
    # people here look only at the price
    price = features.groupby("category")["c_price_advantage"].rank(pct=True)
    label = np.select([price > .7, price < .3], ["recommended", "not_recommended"], "neutral")
    gold = pd.DataFrame({"product_id": features["product_id"], "label": label,
                         "source": ["agreed", "single_A"] * n})
    return features, scores, gold


@pytest.fixture(scope="module")
def trained():
    features, scores, gold = make_data()
    return features, train_scorer(features, scores, gold, background_size=20)


def test_inputs_are_distances_from_the_category_mean():
    features, _, _ = make_data()
    X = model_inputs(features)
    assert list(X.columns) == criteria_ids()
    means = X.groupby(features.set_index("product_id")["category"]).mean()
    assert np.allclose(means, 0)


def test_models_find_what_people_look_at_and_shap_shows_it(trained):
    features, (report, _, values) = trained
    table = pd.DataFrame(report["comparison"]).set_index("model")
    assert {"majority", "weighted_v0", "logreg", "random_forest", "xgboost"} == set(table.index)
    best = report["best_trained_model"]
    assert table.loc[best, "f1_macro"] > 0.8 > table.loc["weighted_v0", "f1_macro"]
    assert report["beats_current_rule"] and table.loc["majority", "f1_macro"] < 0.3
    assert next(iter(report["shap_mean_abs"])) == "price_advantage"
    assert len(values) == len(features) and report["shared"] == 60
    assert set(report["score_vs_people"]) == {"refrigerator", "washing_machine"}


def test_random_labels_do_not_look_learned():
    features, scores, gold = make_data(75)
    gold["label"] = np.random.default_rng(3).permutation(gold["label"].to_numpy())
    X = model_inputs(features)
    y = gold.set_index("product_id")["label"]
    table = compare_models(X.loc[y.index], y, scores.set_index("product_id")["label"], repeats=3)
    assert table.set_index("model").drop(index=["majority", "weighted_v0"])["f1_macro"].max() < 0.45


def test_shap_of_the_weighted_sum_equals_the_contributions_shown_on_the_site():
    features, scores, _ = make_data(20)
    fridges = features[features["category"] == "refrigerator"]
    X = fridges.set_index("product_id")[[f"c_{c}" for c in criteria_ids()]].set_axis(criteria_ids(), axis=1)
    weights = WeightedScorer().weights_for("refrigerator")
    w = np.array([weights[c] for c in X.columns])
    values = shap_table(lambda Z: 100 * np.asarray(Z) @ w, X, X)
    shown = pd.DataFrame(scores.set_index("product_id").loc[X.index, "contributions"].tolist(), index=X.index)
    assert np.allclose(values[criteria_ids()], shown[criteria_ids()])


@pytest.mark.parametrize("name", list(build_models()))
def test_shap_values_add_up_to_the_prediction(name):
    features, _, gold = make_data(20)
    X = model_inputs(features)
    y = gold["label"].map({"not_recommended": 0, "neutral": 1, "recommended": 2}).to_numpy()
    values = shap_table(verdict(fit(build_models()[name], X, y)), X.iloc[:5], X.iloc[:10])
    assert np.allclose(values[criteria_ids()].sum(axis=1) + values["base"], values["value"], atol=0.01)
    assert values["value"].abs().max() <= 100


def test_shap_values_fit_the_explanation_sentences(trained):
    _, (_, _, values) = trained
    row = values.loc["r0", criteria_ids()].to_dict()
    out = build_explanations({"price_tl": 10000.0}, row, [], categories_config()["criteria"], 12)
    assert out and out[0]["criterion"] == max(row, key=lambda c: abs(row[c]))


def test_too_few_products_of_a_label_is_an_error():
    features, scores, gold = make_data()
    gold = gold[gold["label"] != "recommended"]
    with pytest.raises(ValueError, match="en az 5"):
        train_scorer(features, scores, gold)
