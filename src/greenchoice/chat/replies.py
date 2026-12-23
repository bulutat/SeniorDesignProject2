"""Fixed answer sentences in the interface languages; every number comes from chat/search.py.

The conditions as we understood them are always repeated, so a misread question is visible to the
user. The German texts still need a check by a native speaker (decision 20).
"""

from __future__ import annotations

from greenchoice.chat.intent import Intent
from greenchoice.chat.search import Found

FIELDS = {
    "tr": {"price_tl": "fiyat", "capacity": "kapasite", "noise_db": "gürültü", "rating": "kullanıcı puanı",
           "score": "skor", "lifetime_cost_tl": "ömür boyu maliyet",
           "annual_kwh": "yıllık tüketim", "water_l": "yıkama başına su", "warranty_years": "garanti",
           "review_count": "yorum sayısı", "durability_reviews": "dayanıklılık yorumları (olumlu eksi olumsuz)",
           "service_complaints": "servis ve arıza şikâyeti oranı"},
    "en": {"price_tl": "price", "capacity": "capacity", "noise_db": "noise", "rating": "user rating",
           "score": "score", "lifetime_cost_tl": "lifetime cost",
           "annual_kwh": "annual consumption", "water_l": "water per wash", "warranty_years": "warranty",
           "review_count": "number of reviews", "durability_reviews": "durability reviews (praise minus complaints)",
           "service_complaints": "share of service and failure complaints"},
    "de": {"price_tl": "Preis", "capacity": "Kapazität", "noise_db": "Lautstärke", "rating": "Nutzerbewertung",
           "score": "Score", "lifetime_cost_tl": "Gesamtkosten",
           "annual_kwh": "Jahresverbrauch", "water_l": "Wasser pro Waschgang", "warranty_years": "Garantie",
           "review_count": "Zahl der Bewertungen", "durability_reviews": "Bewertungen zur Haltbarkeit (Lob minus Kritik)",
           "service_complaints": "Anteil der Beschwerden über Service und Defekte"},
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
        "unsupported": "Buna göre arama yapamıyorum. Fiyat, kapasite, enerji sınıfı, elektrik ve su tüketimi, gürültü, "
                       "garanti, kullanıcı puanı, yorumlar ve toplam maliyete göre arayabilirim.",
        "words": "adında {v} geçen", "names_only": "Bunu adında yazmayan ürünler dışarıda kaldı.",
        "no_word": "Ürün adlarında geçmiyor: {v}.",
        "left_out": "Şunu aramaya katamadım: {v}.", "part": "sorunuzun bir kısmı",
        "household": "Kapasiteyi {unit} olarak yazarsanız ona göre süzerim.",
        "reviewed": "En az 5 yorumu olan ürünlere bakıldı.",
        "score": "Skor 0 ile 100 arasındadır ve altı kriterin ağırlıklı toplamıdır: enerji verimliliği, uzun vadeli maliyet, "
                 "dayanıklılık, servis ve arıza, fiyat avantajı, genel memnuniyet. Bir ürüne tıklayınca her kriterin skora "
                 "katkısını görürsünüz.",
        "medians": "{field}, ortanca ürün: buzdolabı {fridge} ({fn} üründe biliniyor), çamaşır makinesi {washer} "
                   "({wn} üründe biliniyor).",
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
        "unsupported": "I cannot search by that. I can search by price, capacity, energy class, electricity and water "
                       "use, noise, warranty, user rating, reviews and total cost.",
        "words": "with {v} in the name", "names_only": "Products whose name does not say so were left out.",
        "no_word": "Not in any product name: {v}.",
        "left_out": "I could not include this in the search: {v}.", "part": "a part of your question",
        "household": "If you give the capacity in {unit}, I can filter by it.",
        "reviewed": "Only products with at least 5 reviews were considered.",
        "score": "The score goes from 0 to 100 and is the weighted sum of six criteria: energy efficiency, long-term cost, "
                 "durability, service and failures, price advantage, overall satisfaction. Click a product to see "
                 "what each criterion adds.",
        "medians": "{field}, median product: refrigerator {fridge} (known for {fn}), washing machine {washer} (known for {wn}).",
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
        "unsupported": "Danach kann ich nicht suchen. Möglich sind Preis, Kapazität, Energieklasse, Strom- und "
                       "Wasserverbrauch, Lautstärke, Garantie, Nutzerbewertung, Bewertungstexte und Gesamtkosten.",
        "words": "mit {v} im Namen", "names_only": "Produkte, deren Name das nicht nennt, fehlen hier.",
        "no_word": "In keinem Produktnamen: {v}.",
        "left_out": "Das konnte ich bei der Suche nicht berücksichtigen: {v}.", "part": "ein Teil Ihrer Frage",
        "household": "Wenn Sie die Kapazität in {unit} angeben, kann ich danach filtern.",
        "reviewed": "Berücksichtigt wurden nur Produkte mit mindestens 5 Bewertungstexten.",
        "score": "Der Score reicht von 0 bis 100 und ist die mit Gewichten gebildete Summe aus sechs Kriterien: Energieeffizienz, "
                 "langfristige Kosten, Haltbarkeit, Service und Defekte, Preisvorteil, Gesamtzufriedenheit. Klicken Sie auf "
                 "ein Produkt, um den Beitrag jedes Kriteriums zu sehen.",
        "medians": "{field}, mittleres Produkt: Kühlschrank {fridge} (bei {fn} bekannt), Waschmaschine {washer} (bei {wn} bekannt).",
        "off_topic": "Ich helfe nur bei der Auswahl von Kühlschränken und Waschmaschinen. Beispiel: "
                     "„Welcher Kühlschrank unter 30.000 TL ist am leisesten?“",
        "unclear": "Das habe ich nicht verstanden. Bitte anders formulieren, zum Beispiel: „unter 25.000 TL, mindestens 9 kg“",
    },
}
UNITS = {"refrigerator": "L", "washing_machine": "kg"}
YEARS = {"tr": "yıl", "en": "years", "de": "Jahre"}
SIGNS = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}


def _number(value: float, lang: str) -> str:
    text = f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"
    return text if lang == "en" else text.translate(str.maketrans(",.", ".,"))


def _value(name: str, value: float, lang: str, category: str | None) -> str:
    if name in ("price_tl", "lifetime_cost_tl"):
        return f"{_number(round(value), lang)} TL"
    if name == "service_complaints":
        return {"tr": "%{}", "en": "{}%", "de": "{} %"}[lang].format(_number(value, lang))
    unit = {"noise_db": "dB", "capacity": UNITS.get(category or "", ""), "annual_kwh": "kWh", "water_l": "L",
            "warranty_years": YEARS[lang]}.get(name, "")
    return f"{_number(value, lang)} {unit}".strip()


def _what(intent: Intent, lang: str, category: str | None) -> str:
    t, names = TEXTS[lang], FIELDS[lang]
    parts = [f"{names[c.field]} {SIGNS[c.op]} {_value(c.field, c.value, lang, category)}" for c in intent.conditions]
    for key, values in (("energy", sorted(intent.energy_classes)), ("brands", intent.brands),
                        ("not", intent.exclude_brands), ("models", intent.models)):
        if values:
            parts.append(t[key].format(v=("/" if key == "energy" else t["or"]).join(values)))
    if intent.name_words:
        parts.append(t["words"].format(v=", ".join(f'"{word}"' for word in intent.name_words)))
    return ", ".join(parts)


def _capital(text: str, lang: str) -> str:
    return ("İ" if lang == "tr" and text[0] == "i" else text[0].upper()) + text[1:]


def write_reply(intent: Intent | None, found: Found | None, lang: str, category: str | None) -> str:
    t = TEXTS.get(lang, TEXTS["tr"])
    lang = lang if lang in TEXTS else "tr"
    if intent is None:
        return t["unclear"]
    if intent.kind != "search" or found is None:
        return t[{"off_topic": "off_topic", "explain_score": "score"}.get(intent.kind, "unsupported")]
    names, lines = FIELDS[lang], []
    what = _what(intent, lang, category)
    if what:
        lines.append(t["understood"].format(what=what))
    if found.missing_names:
        lines.append(t["missing"].format(v=", ".join(found.missing_names)))
    if found.missing_words:
        lines.append(t["no_word"].format(v=", ".join(found.missing_words)))
    if not found.ids:
        if not found.missing_names and not found.missing_words:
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
    used = {c.field for c in intent.conditions} | ({intent.sort.field} if intent.sort else set())
    if "service_complaints" in used:
        lines.append(t["reviewed"])
    if intent.name_words and not found.missing_words:
        lines.append(t["names_only"])
    if found.pair and found.matched > 2:
        lines.append(t["one_each"])
    for name, n in found.unknown.items():
        field = names[name] if lang != "tr" else _capital(names[name], lang)
        lines.append(t["unknown"].format(field=field, n=n))
    if intent.not_applied:
        lines.append(t["left_out"].format(v=", ".join(w or t["part"] for w in intent.not_applied)))
    if intent.household and category in UNITS and not any(c.field == "capacity" for c in intent.conditions):
        lines.append(t["household"].format(unit=UNITS[category]))
    return " ".join(lines)


def write_medians(field: str, medians: dict[str, tuple[float, int]], lang: str) -> str:
    (fridge, fn), (washer, wn) = medians["refrigerator"], medians["washing_machine"]
    name = FIELDS[lang][field]
    return TEXTS[lang]["medians"].format(field=_capital(name, lang), fridge=_value(field, fridge, lang, None), fn=fn,
                                         washer=_value(field, washer, lang, None), wn=wn)
