"""Baseline: kategoriye özel ağırlıklı toplam (weighted_v0)."""

from __future__ import annotations

import math

import pandas as pd

from greenchoice.config import categories_config


def is_low_data(n_reviews, cfg: dict | None = None) -> bool:
    """Too few reviews for a recommended / not recommended verdict (decision 26)."""
    minimum = (cfg or categories_config())["defaults"]["min_reviews_for_label"]
    return bool(pd.isna(n_reviews) or n_reviews < minimum)


class WeightedScorer:
    method = "weighted_v0"

    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or categories_config()

    def weights_for(self, category: str, override: dict[str, float] | None = None) -> dict[str, float]:
        """The category's weights with the override on top, summing to 1. Bad weights raise ValueError."""
        weights = dict(self.cfg["categories"][category]["weights"])
        for criterion, weight in (override or {}).items():
            if criterion not in weights:
                raise ValueError(f"Bilinmeyen kriter: {criterion}")
            if not math.isfinite(weight) or weight < 0:
                raise ValueError(f"Ağırlık sıfır veya daha büyük bir sayı olmalı: {criterion}")
            weights[criterion] = float(weight)
        total = sum(weights.values())
        if total <= 0:
            raise ValueError("Ağırlıkların toplamı sıfırdan büyük olmalı")
        return {k: v / total for k, v in weights.items()}

    def points(self, row: dict, weights_override: dict[str, float] | None = None) -> dict[str, float]:
        """Points each criterion adds to one product's score; they sum to the score."""
        weights = self.weights_for(row["category"], weights_override)
        return {k: 100 * w * float(row[f"c_{k}"]) for k, w in weights.items()}

    def breakdown(self, crit: pd.DataFrame, product_id: str,
                  weights_override: dict[str, float] | None = None) -> list[dict]:
        """How one product's score adds up: value x weight = points for each criterion.

        crit: every product of the category. `value` is rounded like sub_scores; the points sum to the score; `impact` is the difference
        from the category's average product. The score is linear in the criteria, so the impacts are
        also its exact SHAP values with the category as background (decision 31).
        """
        row = crit[crit["product_id"] == product_id].iloc[0]
        weights = self.weights_for(row["category"], weights_override)
        return [{"criterion": k, "weight": w, "value": round(100 * float(row[f"c_{k}"]), 1),
                 "points": 100 * w * float(row[f"c_{k}"]),
                 "impact": 100 * w * float(row[f"c_{k}"] - crit[f"c_{k}"].mean())} for k, w in weights.items()]

    def labels_for(self, scores: pd.Series, n_reviews: pd.Series) -> pd.Series:
        """Labels of one category: its best and worst share; no verdict with too few reviews."""
        share = self.cfg["defaults"]["label_shares"]
        high = scores.quantile(1 - share["recommended"])
        low = scores.quantile(share["not_recommended"])
        labels = pd.Series("neutral", index=scores.index)
        if high > low:
            labels[scores >= high] = "recommended"
            labels[scores <= low] = "not_recommended"
        labels[[is_low_data(n, self.cfg) for n in n_reviews]] = "neutral"
        return labels

    def score(self, crit: pd.DataFrame, weights_override: dict[str, float] | None = None) -> pd.DataFrame:
        """crit: product_id, category, n_reviews ve c_<kriter> kolonları.

        Dönüş: product_id, category, method, score (0-100), label, sub_scores (0-100),
        contributions (kategori ortalamasına göre puan etkisi), weights.
        """
        rows = []
        for category, g in crit.groupby("category", sort=False):
            w = self.weights_for(category, weights_override)
            cols = {k: f"c_{k}" for k in w}
            means = {k: g[c].mean() for k, c in cols.items()}
            for _, r in g.iterrows():
                score = 100 * sum(w[k] * r[c] for k, c in cols.items())
                rows.append({
                    "product_id": r["product_id"],
                    "category": category,
                    "method": self.method,
                    "score": round(score, 1),
                    "sub_scores": {k: round(100 * r[c], 1) for k, c in cols.items()},
                    "contributions": {k: 100 * w[k] * (r[c] - means[k]) for k, c in cols.items()},
                    "weights": w,
                })
        out = pd.DataFrame(rows)
        reviews = crit.set_index("product_id")["n_reviews"]
        parts = [self.labels_for(g["score"], g["product_id"].map(reviews))
                 for _, g in out.groupby("category", sort=False)]
        out.insert(out.columns.get_loc("score") + 1, "label", pd.concat(parts))
        return out
