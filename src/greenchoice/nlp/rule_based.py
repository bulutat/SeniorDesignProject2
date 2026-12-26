"""Keyword extractor. v0 reads config/aspects.yaml and is what the site uses; v1 reads the wider
phrases of config/aspects_v1.yaml, written from the train reviews only."""

from __future__ import annotations

import re

from greenchoice.config import aspects_config, aspects_v1_config
from greenchoice.nlp.base import AspectExtractor, AspectMention
from greenchoice.preprocess.text import normalize_text

GAP = r"\w*\s+(?:\w+\s+){0,3}"  # "..." in a phrase: the rest of the word, then at most three words


def _pattern(phrase: str) -> tuple[int, re.Pattern]:
    # match from the start of a word and allow suffixes: "dayanıklı" -> "dayanıklılığı"
    parts = [normalize_text(p) for p in phrase.split("...")]
    return sum(map(len, parts)), re.compile(r"(?<!\w)" + GAP.join(map(re.escape, parts)))


class RuleBasedExtractor(AspectExtractor):
    method = "rule_based_v0"

    def __init__(self, aspects: dict | None = None, method: str | None = None):
        self.method = method or self.method
        aspects = aspects or aspects_config()["aspects"]
        patterns = []
        for aspect, spec in aspects.items():
            for polarity in ("pos", "neg", "ignore"):  # ignore: takes the text, gives no label
                for phrase in spec.get(polarity) or []:
                    length, rx = _pattern(phrase)
                    patterns.append((length, aspect, polarity, rx))
        # Uzun ifadeler önce: "arızasız" "arıza"dan, "çok sessiz" "çok ses"ten önce eşleşir
        patterns.sort(key=lambda p: p[0], reverse=True)
        self._patterns = [(a, pol, rx) for _, a, pol, rx in patterns]

    @classmethod
    def v1(cls) -> RuleBasedExtractor:
        return cls(aspects_v1_config()["aspects"], "rule_based_v1")

    def extract(self, text_clean: str) -> list[AspectMention]:
        taken: list[tuple[int, int]] = []
        mentions = []
        for aspect, polarity, rx in self._patterns:
            for m in rx.finditer(text_clean):
                s, e = m.span()
                if any(s < te and ts < e for ts, te in taken):
                    continue
                taken.append((s, e))
                if polarity == "ignore":
                    continue
                mentions.append(AspectMention(aspect, polarity, m.group(0)))
        return mentions
