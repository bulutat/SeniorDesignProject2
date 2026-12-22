"""Fixed answer sentences in the interface languages; every number comes from chat/search.py.

The conditions as we understood them are always repeated, so a misread question is visible to the
user. The German texts still need a check by a native speaker (decision 20).
"""

from __future__ import annotations

from greenchoice.chat.intent import Intent
from greenchoice.chat.search import Found

FIELDS = {
    "tr": {"price_tl": "fiyat", "capacity": "kapasite", "noise_db": "gürültü", "rating": "kullanıcı puanı",
           "score": "skor", "lifetime_cost_tl": "ömür boyu maliyet"},
    "en": {"price_tl": "price", "capacity": "capacity", "noise_db": "noise", "rating": "user rating",
           "score": "score", "lifetime_cost_tl": "lifetime cost"},
    "de": {"price_tl": "Preis", "capacity": "Kapazität", "noise_db": "Lautstärke", "rating": "Nutzerbewertung",
           "score": "Score", "lifetime_cost_tl": "Gesamtkosten"},
}
TEXTS = {
    "tr": {
        "understood": "Aradığım: {what}.", "energy": "enerji sınıfı {v}", "brands": "marka {v}", "not": "{v} hariç",
        "models": "model {v}", "or": " veya ",
        "best": "{total} üründen {matched} tanesi uyuyor; en yüksek skorlular aşağıda.",
        "all": "{total} ürün içinde en yüksek skorlular aşağıda.",
        "extreme": "{field} bilgisi {known} üründe var; {edge} değer {value}.",
        "low": "en düşük", "high": "en yüksek", "tied": "Bu değerde {tied} ürün var.",
        "rated": "En az 10 değerlendirmesi olan ürünlere bakıldı.",
        "unknown": "{field} bilgisi olmayan {n} ürün dışarıda kaldı.",
        "none": "Bu koşullara uyan ürün yok.", "missing": "Listemizde bulunamadı: {v}.",
        "found_model": "Listemizde {matched} ilan var.",
        "one_each": "Her modelden sıralamada en üstteki ilan aşağıda.",
        "unsupported": "Bu bilgi verimizde yok. Fiyat, enerji sınıfı, kapasite, gürültü, kullanıcı puanı ve "
                       "ömür boyu maliyete göre arama yapabilirim.",
        "off_topic": "Yalnızca buzdolabı ve çamaşır makinesi seçmenize yardım edebilirim. Örnek: "
                     "\"30.000 TL altı en sessiz buzdolabı hangisi?\"",
        "unclear": "Soruyu anlayamadım, başka türlü yazar mısınız? Örnek: \"25.000 TL altı, en az 9 kg\"",
    },
    "en": {
        "understood": "Searching for: {what}.", "energy": "energy class {v}", "brands": "brand {v}",
        "not": "not {v}", "models": "model {v}", "or": " or ",
        "best": "{matched} of {total} products match; the best scored are below.",
        "all": "The best scored of {total} products are below.",
        "extreme": "We know the {field} of {known} products; the {edge} value is {value}.",
        "low": "lowest", "high": "highest", "tied": "{tied} products share this value.",
        "rated": "Only products with at least 10 ratings were considered.",
        "unknown": "Left out because the {field} is unknown: {n}.",
        "none": "No product meets these conditions.", "missing": "Not in our list: {v}.",
        "found_model": "Listings in our list: {matched}.",
        "one_each": "The top-ranked listing of each model is below.",
        "unsupported": "Our data does not include this. I can search by price, energy class, capacity, noise, "
                       "user rating and lifetime cost.",
        "off_topic": "I can only help you choose a refrigerator or a washing machine. Example: "
                     "\"Which is the quietest fridge under 30,000 TL?\"",
        "unclear": "I did not understand the question. Could you rephrase it? Example: \"under 25,000 TL, at least 9 kg\"",
    },
    "de": {
        "understood": "Gesucht: {what}.", "energy": "Energieklasse {v}", "brands": "Marke {v}", "not": "ohne {v}",
        "models": "Modell {v}", "or": " oder ",
        "best": "{matched} von {total} Produkten passen; die mit dem höchsten Score stehen unten.",
        "all": "Die Produkte mit dem höchsten Score von {total} stehen unten.",
        "extreme": "{field}: bei {known} Produkten bekannt; der {edge} Wert ist {value}.",
        "low": "niedrigste", "high": "höchste", "tied": "Diesen Wert haben {tied} Produkte.",
        "rated": "Berücksichtigt wurden nur Produkte mit mindestens 10 Bewertungen.",
        "unknown": "Nicht berücksichtigt, weil die Angabe {field} fehlt: {n}.",
        "none": "Kein Produkt erfüllt diese Bedingungen.", "missing": "Nicht in unserer Liste: {v}.",
        "found_model": "Angebote in unserer Liste: {matched}.",
        "one_each": "Unten steht je Modell das bestplatzierte Angebot.",
        "unsupported": "Das steht nicht in unseren Daten. Ich kann nach Preis, Energieklasse, Kapazität, Lautstärke, "
                       "Nutzerbewertung und Gesamtkosten suchen.",
        "off_topic": "Ich helfe nur bei der Auswahl von Kühlschränken und Waschmaschinen. Beispiel: "
                     "„Welcher Kühlschrank unter 30.000 TL ist am leisesten?“",
        "unclear": "Das habe ich nicht verstanden. Bitte anders formulieren, zum Beispiel: „unter 25.000 TL, mindestens 9 kg“",
    },
}
UNITS = {"refrigerator": "L", "washing_machine": "kg"}
SIGNS = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}


def _number(value: float, lang: str) -> str:
    text = f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"
    return text if lang == "en" else text.translate(str.maketrans(",.", ".,"))


def _value(name: str, value: float, lang: str, category: str | None) -> str:
    if name in ("price_tl", "lifetime_cost_tl"):
        return f"{_number(round(value), lang)} TL"
    unit = {"noise_db": "dB", "capacity": UNITS.get(category or "", "")}.get(name, "")
    return f"{_number(value, lang)} {unit}".strip()


def _what(intent: Intent, lang: str, category: str | None) -> str:
    t, names = TEXTS[lang], FIELDS[lang]
    parts = [f"{names[c.field]} {SIGNS[c.op]} {_value(c.field, c.value, lang, category)}" for c in intent.conditions]
    for key, values in (("energy", sorted(intent.energy_classes)), ("brands", intent.brands),
                        ("not", intent.exclude_brands), ("models", intent.models)):
        if values:
            parts.append(t[key].format(v=("/" if key == "energy" else t["or"]).join(values)))
    return ", ".join(parts)


def _capital(text: str, lang: str) -> str:
    return ("İ" if lang == "tr" and text[0] == "i" else text[0].upper()) + text[1:]


def write_reply(intent: Intent | None, found: Found | None, lang: str, category: str | None) -> str:
    t = TEXTS.get(lang, TEXTS["tr"])
    lang = lang if lang in TEXTS else "tr"
    if intent is None:
        return t["unclear"]
    if intent.kind != "search" or found is None:
        return t["unsupported" if intent.kind == "unsupported" else "off_topic"]
    names, lines = FIELDS[lang], []
    what = _what(intent, lang, category)
    if what:
        lines.append(t["understood"].format(what=what))
    if found.missing_names:
        lines.append(t["missing"].format(v=", ".join(found.missing_names)))
    if not found.ids:
        if not found.missing_names:
            lines.append(t["none"])
    elif intent.sort and found.best_value is not None:
        by = intent.sort.field
        edge = t["low" if intent.sort.direction == "asc" else "high"]
        field = names[by] if lang == "en" else _capital(names[by], lang)
        lines.append(t["extreme"].format(field=field, known=found.known, edge=edge,
                                         value=_value(by, found.best_value, lang, category)))
        if found.tied > 1:
            lines.append(t["tied"].format(tied=found.tied))
        if by == "rating":
            lines.append(t["rated"])
    elif intent.models:
        lines.append(t["found_model"].format(matched=found.matched))
    else:
        lines.append(t["best" if what else "all"].format(total=found.total, matched=found.matched))
    if found.pair and found.matched > 2:
        lines.append(t["one_each"])
    for name, n in found.unknown.items():
        field = names[name] if lang != "tr" else _capital(names[name], lang)
        lines.append(t["unknown"].format(field=field, n=n))
    return " ".join(lines)
