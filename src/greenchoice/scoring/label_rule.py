"""How much the label rule of decision 26 depends on its two numbers.

There is no "true" label to compare with, so this does not find a correct threshold. It measures
two things a threshold should have:

- `share_stability`: when an assumption changes (the scenarios of scoring/sensitivity.py), how many
  recommended / not recommended products keep their label, for different sizes of the two groups.
- `review_stability`: when a product with many reviews is judged from only n of them, how often it
  still gets the label that all its reviews give it. This shows how many reviews a verdict needs.

`review_count_effect` asks whether the score rises just because a product has more reviews.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from greenchoice.config import categories_config
from greenchoice.scoring.sensitivity import scenarios, scores_for

SHARES = (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40)
REVIEW_COUNTS = (1, 2, 3, 5, 8, 10, 15, 20)
VERDICTS = ("recommended", "not_recommended")
SMOOTHING = 2.0  # as in nlp/aggregate.py


def with_rule(cfg: dict, share: float | None = None, min_reviews: int | None = None) -> dict:
    out = copy.deepcopy(cfg)
    if share is not None:
        out["defaults"]["label_shares"] = dict.fromkeys(VERDICTS, share)
    if min_reviews is not None:
        out["defaults"]["min_reviews_for_label"] = min_reviews
    return out


def share_stability(features: pd.DataFrame, cfg: dict | None = None, shares=SHARES) -> pd.DataFrame:
    """One row per category and group size: how the verdicts behave over all scenarios."""
    cfg = cfg or categories_config()
    rows = []
    for share in shares:
        base = scores_for(features, with_rule(cfg, share))
        others = [scores_for(features, c) for c in scenarios(with_rule(cfg, share)).values()]
        for category, g in base.groupby("category"):
            label = g.set_index("product_id")["label"]
            score = g.set_index("product_id")["score"]
            judged = label.index[label.isin(VERDICTS)]
            moved = [o.set_index("product_id")["label"].reindex(judged) for o in others]
            kept = [float((m == label[judged]).mean()) for m in moved]
            reversed_ = [int((m.isin(VERDICTS) & (m != label[judged])).sum()) for m in moved]
            rows.append({"category": category, "share": share, "judged": len(judged),
                         "kept_mean": round(float(np.mean(kept)), 3), "kept_worst": round(min(kept), 3),
                         "reversed_worst": max(reversed_),
                         "score_gap": round(float(score[label == VERDICTS[0]].min()
                                                  - score[label == VERDICTS[1]].max()), 1)})
    return pd.DataFrame(rows)


def _review_flags(reviews: pd.DataFrame, aspects: pd.DataFrame) -> pd.DataFrame:
    """One row per review: does it praise or fault durability, does it report a service issue."""
    def has(rows: pd.Series) -> pd.Series:
        return reviews["review_id"].isin(set(aspects.loc[rows, "review_id"]))

    negative = aspects["polarity"] == "neg"
    return pd.DataFrame({
        "product_id": reviews["product_id"].to_numpy(),
        "pos": has((aspects["aspect"] == "durability") & ~negative).to_numpy(),
        "neg": has((aspects["aspect"] == "durability") & negative).to_numpy(),
        "issue": has(aspects["aspect"].isin(["service", "failure"]) & negative).to_numpy(),
    })


def _review_points(flags: np.ndarray, weights: dict[str, float]) -> np.ndarray:
    """Points from the two criteria that only the reviews decide; flags: draws x reviews x 3."""
    pos, neg, issue = flags.sum(axis=1).T
    durability = ((pos - neg) / (pos + neg + SMOOTHING) + 1) / 2
    return 100 * (weights["durability"] * durability + weights["service"] * (1 - issue / flags.shape[1]))


def review_stability(features: pd.DataFrame, reviews: pd.DataFrame, aspects: pd.DataFrame, cfg: dict | None = None,
                     counts=REVIEW_COUNTS, enough: int = 30, draws: int = 500, seed: int = 491) -> pd.DataFrame:
    """Products with at least `enough` reviews, judged again from n random ones of their own.

    The category's cut-off scores stay as they are; only the review criteria of the product change.
    """
    cfg = cfg or categories_config()
    rng = np.random.default_rng(seed)
    base = scores_for(features, cfg)
    flags = _review_flags(reviews, aspects).groupby("product_id")
    by_product = {pid: g[["pos", "neg", "issue"]].to_numpy(int) for pid, g in flags}
    if not any(len(own) >= enough for own in by_product.values()):
        raise ValueError(f"En az {enough} yorumu olan ürün yok")
    rows = []
    for category, g in base.groupby("category"):
        weights = cfg["categories"][category]["weights"]
        shares = cfg["defaults"]["label_shares"]
        high, low = g["score"].quantile(1 - shares["recommended"]), g["score"].quantile(shares["not_recommended"])

        def verdict(score, high=high, low=low):
            return np.where(score >= high, 1, np.where(score <= low, -1, 0))

        many = [(r.product_id, r.score) for r in g.itertuples() if len(by_product.get(r.product_id, ())) >= enough]
        for n in counts:
            same, reversed_, shift = [], [], []
            for pid, score in many:
                own = by_product[pid]
                full = _review_points(own[None], weights)[0]
                picks = np.argsort(rng.random((draws, len(own))), axis=1)[:, :n]
                again = score - full + _review_points(own[picks], weights)
                truth = int(verdict(score))
                got = verdict(np.round(again, 1))
                same.append((got == truth).mean())
                reversed_.append((got * truth == -1).mean())
                shift.append((again - score).mean())
            rows.append({"category": category, "reviews": n, "products": len(many),
                         "same_label": round(float(np.mean(same)), 3),
                         "reversed": round(float(np.mean(reversed_)), 3),
                         "score_shift": round(float(np.mean(shift)), 1)})
    return pd.DataFrame(rows)


def low_data_share(features: pd.DataFrame, counts=REVIEW_COUNTS) -> pd.DataFrame:
    """How many products get no verdict when at least n reviews are asked for."""
    return pd.DataFrame([{"category": category, "min_reviews": n, "no_verdict": int((g["n_reviews"] < n).sum()),
                          "products": len(g)} for n in counts for category, g in features.groupby("category")])


def review_count_effect(features: pd.DataFrame, cfg: dict | None = None) -> pd.DataFrame:
    """Spearman correlation of the number of reviews with the score and with the durability balance."""
    scores = scores_for(features, cfg or categories_config()).set_index("product_id")["score"]
    rows = []
    for category, g in features.groupby("category"):
        rows.append({"category": category,
                     "with_score": round(float(g["n_reviews"].corr(g["product_id"].map(scores), method="spearman")), 2),
                     "with_durability": round(float(g["n_reviews"].corr(g["durability_score"], method="spearman")), 2)})
    return pd.DataFrame(rows)
