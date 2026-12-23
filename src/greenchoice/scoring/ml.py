"""Trained scoring models against the weighted sum, on labels given by people (tasks A3.1, A3.2).

Target: data/annotations/product_gold.csv (`greenchoice collect-product-labels`).
Input: the six criteria the weighted sum uses, minus their category mean, because people judged each
product among similar ones. Every method is measured on the same repeated, stratified folds:

- `majority`: always the most common label; a method below it has learned nothing.
- `weighted_v0`: the label rule the site uses now. It is not trained, so it only gets measured.
- `logreg`, `random_forest`, `xgboost`: trained on the other folds.

The data are small (about 150 products), so the spread over the folds matters as much as the mean.
The best model is picked with the same folds that measure it, which flatters it a little.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from greenchoice.config import criteria_ids
from greenchoice.evaluation import LABEL_ORDER, score_agreement

SEED = 42
CLASSES = list(LABEL_ORDER)  # position = class number: not_recommended, neutral, recommended
BASELINES = ("majority", "weighted_v0")


def build_models(random_state: int = SEED) -> dict:
    models = {
        "logreg": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=3,
                                                random_state=random_state),
    }
    try:
        from xgboost import XGBClassifier  # ml extra'sı: pip install -e ".[ml]"
        models["xgboost"] = XGBClassifier(n_estimators=100, max_depth=2, learning_rate=0.05,
                                          random_state=random_state, n_jobs=1)
    except ImportError:
        pass
    return models


def fit(model, X: pd.DataFrame, y: np.ndarray):
    """Every model gets the same class weights, so rare labels count as much as common ones."""
    weight = compute_sample_weight("balanced", y)
    name = "logisticregression__sample_weight" if hasattr(model, "steps") else "sample_weight"
    return model.fit(X, y, **{name: weight})


def model_inputs(features: pd.DataFrame) -> pd.DataFrame:
    """All products -> one column per criterion, as the distance from the category mean."""
    columns = [f"c_{c}" for c in criteria_ids()]
    values = features[columns] - features.groupby("category")[columns].transform("mean")
    return values.set_axis(criteria_ids(), axis=1).set_index(pd.Index(features["product_id"]))


def compare_models(X: pd.DataFrame, y: pd.Series, rule: pd.Series, shared: set[str] | None = None,
                   folds: int = 5, repeats: int = 5) -> pd.DataFrame:
    """Accuracy and macro F1 of every method: mean and standard deviation over the same folds.

    shared: products two people agreed on. `accuracy_shared` is measured on these only, still on
    predictions made while the product was held out.
    """
    counts = y.value_counts().reindex(CLASSES, fill_value=0)
    if counts.min() < folds:
        raise ValueError(f"her etiketten en az {folds} ürün gerekiyor, şu an: {counts.to_dict()}")
    target = y.map(LABEL_ORDER).to_numpy()
    rule_codes = rule.loc[y.index].map(LABEL_ORDER).to_numpy()
    is_shared = y.index.isin(shared or set())
    models = build_models()
    rows = []
    for train, test in RepeatedStratifiedKFold(n_splits=folds, n_repeats=repeats,
                                               random_state=SEED).split(X, target):
        predictions = {"majority": np.full(len(test), np.bincount(target[train]).argmax()),
                       "weighted_v0": rule_codes[test]}
        for name, model in models.items():
            predictions[name] = fit(model, X.iloc[train], target[train]).predict(X.iloc[test])
        for name, predicted in predictions.items():
            both = is_shared[test]
            rows.append({"model": name, "accuracy": accuracy_score(target[test], predicted),
                         "f1_macro": f1_score(target[test], predicted, average="macro",
                                              labels=range(len(CLASSES)), zero_division=0),
                         "hits": (predicted[both] == target[test][both]).sum(), "n": both.sum()})
    table = pd.DataFrame(rows)
    grouped = table.groupby("model")
    out = grouped[["accuracy", "f1_macro"]].mean().join(
        grouped[["accuracy", "f1_macro"]].std().add_suffix("_std"))
    if is_shared.any():
        out["accuracy_shared"] = grouped["hits"].sum() / grouped["n"].sum()
    return out.sort_values("f1_macro", ascending=False).reset_index()


def verdict(model) -> Callable[[np.ndarray], np.ndarray]:
    """The number SHAP explains: P(recommended) - P(not recommended), in points from -100 to 100."""
    classes = list(model.classes_)
    up, down = classes.index(LABEL_ORDER["recommended"]), classes.index(LABEL_ORDER["not_recommended"])

    def value(X) -> np.ndarray:
        p = model.predict_proba(pd.DataFrame(X, columns=criteria_ids()))
        return 100.0 * (p[:, up].astype(float) - p[:, down].astype(float))

    return value


def shap_table(predict: Callable, X: pd.DataFrame, background: pd.DataFrame) -> pd.DataFrame:
    """Exact SHAP values: one row per product, one column per criterion, plus `base` and `value`.

    base + the criteria = value. Six criteria mean only 64 combinations, so nothing is sampled.
    """
    import shap  # ml extra'sı: pip install -e ".[ml]"

    masker = shap.maskers.Independent(background.to_numpy(), max_samples=len(background))
    found = shap.explainers.Exact(predict, masker)(X.to_numpy())
    out = pd.DataFrame(found.values, index=X.index, columns=X.columns)
    out["base"] = found.base_values
    out["value"] = predict(X.to_numpy())
    gap = (out[[*X.columns, "base"]].sum(axis=1) - out["value"]).abs().max()
    if gap > 0.01:
        raise ValueError(f"SHAP değerleri tahmine toplanmıyor (en büyük fark {gap:.3f} puan)")
    return out


def train_scorer(features: pd.DataFrame, scores: pd.DataFrame, gold: pd.DataFrame,
                 background_size: int = 50) -> tuple[dict, object, pd.DataFrame]:
    """-> (report, best trained model fitted on all labels, SHAP values of every product)."""
    X = model_inputs(features)
    unknown = sorted(set(gold["product_id"]) - set(X.index))
    if unknown:
        raise ValueError(f"etiketli ürünler veritabanında yok: {unknown[:5]}")
    y = gold.set_index("product_id")["label"]
    by_id = scores.set_index("product_id")
    shared = set(gold.loc[gold["source"].isin(["agreed", "decided"]), "product_id"])
    table = compare_models(X.loc[y.index], y, by_id["label"], shared)
    best = table.loc[~table["model"].isin(BASELINES), "model"].iloc[0]
    model = fit(build_models()[best], X.loc[y.index], y.map(LABEL_ORDER).to_numpy())
    background = X.sample(n=min(background_size, len(X)), random_state=SEED)
    values = shap_table(verdict(model), X, background)
    importance = values[X.columns].abs().mean().sort_values(ascending=False)
    # scores of the two categories are on different levels, so ranks are compared inside each
    category = by_id["category"]
    agreement = {name: score_agreement(by_id.loc[ids, "score"], y.loc[ids])
                 for name, ids in y.index.to_series().groupby(category.loc[y.index]).groups.items()}
    report = {"products": len(y), "shared": len(shared), "labels": y.value_counts().to_dict(),
              "comparison": table.round(3).to_dict("records"), "best_trained_model": best,
              "beats_current_rule": bool(table.set_index("model")["f1_macro"][best]
                                         > table.set_index("model")["f1_macro"]["weighted_v0"]),
              "score_vs_people": agreement, "shap_mean_abs": importance.round(2).to_dict()}
    return report, model, values
