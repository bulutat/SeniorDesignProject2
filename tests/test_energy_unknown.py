"""Decision 48: unknown annual consumption must not score better than a known one of the same class."""

import pandas as pd
import pytest

from greenchoice.scoring.criteria import compute_criteria


def _features(*rows: tuple[str, str | None, float | None]) -> pd.DataFrame:
    """rows: (category, energy class, annual kWh). Everything else is unknown."""
    frame = pd.DataFrame(rows, columns=["category", "energy_class", "annual_kwh"])
    others = ["tco_tl", "durability_score", "service_issue_rate", "price_tl",
              "rating_avg", "review_rating_avg", "rating_count"]
    return frame.assign(**{c: float("nan") for c in others}, n_reviews=0)


def _energy(frame: pd.DataFrame) -> list[float]:
    return compute_criteria(frame)["c_energy_efficiency"].tolist()


def test_unknown_consumption_gets_the_median_of_its_class():
    # consumption scores (lowest 40 -> 1, highest 100 -> 0): 1, 5/6, 2/3 for the A products
    frame = _features(("washing_machine", "A", 40), ("washing_machine", "A", 50),
                      ("washing_machine", "A", 60), ("washing_machine", "A", None),
                      ("washing_machine", "E", 100))
    scores = _energy(frame)
    assert scores[3] == pytest.approx((1 + 5 / 6) / 2)
    assert scores[:3] == pytest.approx([1.0, (1 + 5 / 6) / 2, (1 + 2 / 3) / 2])


def test_filled_consumption_is_not_reported_as_missing_data():
    frame = _features(("washing_machine", "A", 40), ("washing_machine", "A", None),
                      ("washing_machine", "E", 100))
    assert "energy_efficiency" not in compute_criteria(frame)["imputed"].iloc[1]


def test_class_without_any_known_consumption_uses_the_category_median():
    # F has no known consumption; the category's consumption scores are 1, 0.5, 0 -> median 0.5
    frame = _features(("refrigerator", "A", 100), ("refrigerator", "C", 200),
                      ("refrigerator", "E", 300), ("refrigerator", "F", None))
    assert _energy(frame)[3] == pytest.approx((1 / 6 + 0.5) / 2)


def test_median_does_not_cross_categories():
    frame = _features(("washing_machine", "A", 40), ("washing_machine", "E", 100),
                      ("refrigerator", "A", None), ("refrigerator", "C", 200),
                      ("refrigerator", "E", 400), ("refrigerator", "F", 300))
    # refrigerator consumption scores: 1, 0, 0.5 -> category median 0.5 (no A fridge has a value)
    assert _energy(frame)[2] == pytest.approx((1.0 + 0.5) / 2)


def test_without_class_and_consumption_it_stays_imputed():
    frame = _features(("washing_machine", "A", 40), ("washing_machine", "E", 100),
                      ("washing_machine", None, None))
    result = compute_criteria(frame)
    assert "energy_efficiency" in result["imputed"].iloc[2]
    assert result["c_energy_efficiency"].iloc[2] == pytest.approx((1.0 + 1 / 6) / 2)


def test_category_without_any_consumption_scores_by_class_only():
    frame = _features(("washing_machine", "A", None), ("washing_machine", "D", None))
    assert _energy(frame) == pytest.approx([1.0, 3 / 6])


def test_unknown_class_with_known_consumption_uses_consumption_only():
    frame = _features(("washing_machine", None, 40), ("washing_machine", "E", 100))
    assert _energy(frame)[0] == pytest.approx(1.0)
