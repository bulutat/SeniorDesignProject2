"""Two extractors side by side: each aspect is read by the one that did better on the validation reviews.

The split was fixed on 2026-12-25, before the second test was measured or its labels read
(decision 45).
"""

from __future__ import annotations

import pandas as pd

from greenchoice.nlp.base import AspectExtractor, AspectMention

MODEL_ASPECTS = frozenset({"service", "failure"})  # the wider rules read all the others


class HybridExtractor(AspectExtractor):
    method = "hybrid_v0"

    def __init__(self, rules: AspectExtractor, model: AspectExtractor):
        self.rules, self.model = rules, model

    def extract(self, text_clean: str) -> list[AspectMention]:
        return [*(m for m in self.rules.extract(text_clean) if m.aspect not in MODEL_ASPECTS),
                *(m for m in self.model.extract(text_clean) if m.aspect in MODEL_ASPECTS)]

    def extract_df(self, reviews: pd.DataFrame, column: str = "text_product") -> pd.DataFrame:
        rules, model = (x.extract_df(reviews, column=column) for x in (self.rules, self.model))
        parts = [rules[~rules["aspect"].isin(MODEL_ASPECTS)], model[model["aspect"].isin(MODEL_ASPECTS)]]
        return pd.concat(parts, ignore_index=True).assign(method=self.method)
