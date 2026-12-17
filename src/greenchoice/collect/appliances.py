"""Which shop titles are household refrigerators or washing machines.

Shared by every candidate source (saved Hepsiburada pages, Trendyol category pages), so the same
title is judged the same way whichever shop listed it. Rules found on real pages on 2026-11-02.
"""

from __future__ import annotations

import re

from greenchoice.preprocess.text import tr_lower

# "3'lü Beyaz Eşya Paketi", "... Seti", "Çamaşır Mk.+Kurutma Mk.". A bare "+" is not enough:
# "20+ Program", "A+++" and "İkili Soğutma" are features of single appliances.
BUNDLE = re.compile(r"paket|\bset\b|\d'l[iıuü]\b"
                    r"|(?:\s\+\s|\.\+).*(?:bulaşık|kurutma|ütü|fırın|ocak|davlumbaz|buzdolabı|çamaşır)")
MIN_APPLIANCE_PRICE_TL = 5000  # filters, cleaners and other accessories that carry the same words


def appliance_category(title: str, price: float) -> str | None:
    """"refrigerator", "washing_machine" or None for bundles, accessories and other appliances."""
    lowered = tr_lower(title)
    if BUNDLE.search(lowered) or price < MIN_APPLIANCE_PRICE_TL:
        return None
    if "buzdolabı" in lowered:
        return "refrigerator"
    if "çamaşır makinesi" in lowered and "kurutma" not in lowered:
        return "washing_machine"
    return None  # dishwashers, dryers, washer-dryers and everything else


def listing_title(brand: str, name: str) -> str:
    """Shops list the brand apart from a title that may or may not start with it."""
    return name if not brand or tr_lower(name).startswith(tr_lower(brand)) else f"{brand} {name}"
