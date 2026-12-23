"""100 new questions, written and frozen on 23.12.2026 before the assistant got its new fields.

Written by a language model (Claude), not by customers; see docs/asistan-olcumu.md for what that means.
Each question carries the rule for a right answer, checked against our own data. `r` and `w` are the
category that is open on the page. Do not tune the assistant on these: once they have been used for
that, a new set is needed.
"""

from __future__ import annotations

import re

import pandas as pd

from greenchoice.chat.eval_cases import Case, Check, Verdict, no_products
from greenchoice.preprocess.text import tr_lower

R, W = "refrigerator", "washing_machine"
MIN_VOTES, MIN_REVIEWS = 10, 5
OPS = {"<": pd.Series.lt, "<=": pd.Series.le, ">": pd.Series.gt, ">=": pd.Series.ge, "=": pd.Series.eq}


def _values(df: pd.DataFrame, name: str) -> pd.Series:
    t = df.set_index("product_id")
    num = {c: pd.to_numeric(t[c], errors="coerce") for c in t.columns if c in (
        "price_tl", "capacity", "noise_db", "score", "tco_tl", "annual_kwh", "water_l_per_cycle", "warranty_years",
        "n_reviews", "rating_count", "rating_avg", "review_rating_avg", "durability_pos", "durability_neg",
        "service_issue_rate")}
    if name in ("rating", "rated"):
        stars = num["rating_avg"].fillna(num["review_rating_avg"])
        return stars if name == "rating" else stars.where(num["rating_count"].fillna(0) >= MIN_VOTES)
    if name == "durability":
        return num["durability_pos"] - num["durability_neg"]
    if name == "service":
        return num["service_issue_rate"].where(num["n_reviews"] >= MIN_REVIEWS)
    return num[name]


def _plain(text: object) -> str:
    return re.sub(r"[^0-9a-z]", "", tr_lower(str(text)).translate(str.maketrans("çğıöşü", "cgiosu")))


def find(*where: tuple, brands: str = "", no_brands: str = "", energy: str = "", named: str = "",
         best: str = "score", low: bool = False) -> Check:
    """Only products that meet everything, the best of them first; nothing when nothing does."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        t = df.set_index("product_id")
        keep = pd.Series(True, index=t.index)
        for name, op, value in where:
            keep &= OPS[op](_values(df, name), value)
        brand = t["brand"].map(_plain)
        if brands:
            keep &= brand.isin(brands.split())
        keep &= ~brand.isin(no_brands.split())
        if energy:
            keep &= t["energy_class"].isin(list(energy))
        if named:
            keep &= t["name"].map(_plain).str.contains(_plain(named), regex=False)
        value = _values(df, best)[keep].dropna()
        if value.empty:
            return Verdict(not ids, None, "nothing matches")
        target = value.min() if low else value.max()
        ok = bool(ids) and all(i in value.index for i in ids) and bool(value[ids[0]] == target)
        return Verdict(ok, None, f"{len(value)} match; best {best} {target:g}")
    return check


def one_of(*checks: Check) -> Check:
    """The question has more than one fair reading."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        verdicts = [c(df, reply, ids) for c in checks]
        return next((v for v in verdicts if v.products_ok), verdicts[0])
    return check


def model(*codes: str) -> Check:
    """Only listings of these models, and at least one of each that we have."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        names = df.set_index("product_id")["name"].map(_plain)
        hits = [set(names.index[names.str.contains(_plain(c), regex=False)]) for c in codes]
        ok = set(ids) <= set().union(*hits) and all(not h or h & set(ids) for h in hits) and (bool(ids) or not any(hits))
        return Verdict(ok, None, f"listings {[len(h) for h in hits]}")
    return check


def reply_has(*parts: str, products: bool | None = None) -> Check:
    """The sentence says one of these; products: whether products must (True) or must not (False) follow."""
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        said = any(tr_lower(p) in tr_lower(reply) for p in parts)
        return Verdict(said and (products is None or bool(ids) == products), None, f"must say {parts}")
    return check


def both(*checks: Check) -> Check:
    def check(df: pd.DataFrame, reply: str, ids: list[str]) -> Verdict:
        verdicts = [c(df, reply, ids) for c in checks]
        return next((v for v in verdicts if not v.products_ok), verdicts[0])
    return check


# A wish that our data cannot meet must be named as not used, not dropped in silence.
LEFT_OUT = reply_has("katamadım", products=True)
SCORE = reply_has("ağırlık", "weight", "gewicht")
OPEN_WISH = one_of(LEFT_OUT, no_products)

QUESTIONS: tuple[tuple[str, str, str, Check], ...] = (
    (R, "tr", "35 bin altı en iyi buzdolabı", find(("price_tl", "<", 35000))),
    (W, "tr", "25 bine kadar çamaşır makinesi öner", find(("price_tl", "<=", 25000))),
    (W, "tr", "en pahalı çamaşır makineniz hangisi", find(best="price_tl")),
    (R, "tr", "50 bin üstü buzdolaplarından en iyisi", find(("price_tl", ">", 50000))),
    (W, "tr", "15 ila 22 bin arası makine bakıyorum", find(("price_tl", ">=", 15000), ("price_tl", "<=", 22000))),
    (R, "tr", "Beko buzdolabı önerir misiniz", find(brands="beko")),
    (W, "tr", "Samsung çamaşır makinelerinin en ucuzu", find(brands="samsung", best="price_tl", low=True)),
    (R, "tr", "LG dolaplardan puanı en yüksek olan hangisi", one_of(find(brands="lg"), find(brands="lg", best="rated"))),
    (W, "tr", "vestel ya da regal, hangisi daha iyi", find(brands="vestel regal")),
    (R, "tr", "Samsung istemiyorum, 40 bin altı ne önerirsin", find(("price_tl", "<", 40000), no_brands="samsung")),
    (W, "tr", "12 kilo çamaşır yıkayan makine var mı",
     one_of(find(("capacity", "=", 12)), find(("capacity", ">=", 12)))),
    (W, "tr", "en az 10 kiloluk en ucuz makine", find(("capacity", ">=", 10), best="price_tl", low=True)),
    (R, "tr", "600 litreden büyük buzdolabı var mı", find(("capacity", ">", 600))),
    (R, "tr", "300 litre civarı küçük bir buzdolabı",
     one_of(*(find(("capacity", ">=", 300 - d), ("capacity", "<=", 300 + d)) for d in (15, 20, 30, 40, 50)))),
    (R, "tr", "400 ile 500 litre arası en ucuz dolap",
     find(("capacity", ">=", 400), ("capacity", "<=", 500), best="price_tl", low=True)),
    (W, "tr", "7 kiloluk makinelerden hangisi en iyi", find(("capacity", "=", 7))),
    (R, "tr", "en sessiz çalışan dolap", find(best="noise_db", low=True)),
    (W, "tr", "gürültüsü 73 desibeli geçmeyen makineler", find(("noise_db", "<=", 73))),
    (R, "tr", "38 desibelin altında buzdolabı", find(("noise_db", "<", 38))),
    (W, "tr", "yılda en az elektrik tüketen çamaşır makinesi", find(best="annual_kwh", low=True)),
    (R, "tr", "yıllık tüketimi 260 kWh altında olan dolaplar", find(("annual_kwh", "<", 260))),
    (R, "tr", "250 kwh altı ve 50 bin altı buzdolabı var mı", find(("annual_kwh", "<", 250), ("price_tl", "<", 50000))),
    (W, "tr", "100 kwh'ten az yakan makine", find(("annual_kwh", "<", 100))),
    (W, "tr", "en az su harcayan çamaşır makinesi hangisi", find(best="water_l_per_cycle", low=True)),
    (W, "tr", "yıkama başına 46 litreden az su kullanan makineler", find(("water_l_per_cycle", "<", 46))),
    (W, "tr", "suyu az harcayan bir Bosch makine", find(brands="bosch", best="water_l_per_cycle", low=True)),
    (W, "tr", "5 yıl ve üzeri garantili çamaşır makinesi", find(("warranty_years", ">=", 5))),
    (R, "tr", "en uzun garantili buzdolabı", find(best="warranty_years")),
    (R, "tr", "3 yıl garantisi olan en ucuz dolap", one_of(find(("warranty_years", ">=", 3), best="price_tl", low=True),
                                                           find(("warranty_years", "=", 3), best="price_tl", low=True))),
    (W, "tr", "en çok değerlendirilen çamaşır makinesi hangisi", one_of(find(best="n_reviews"), find(best="rating_count"))),
    (R, "tr", "en az 50 yorumu olan buzdolaplarından en iyisi", find(("n_reviews", ">=", 50))),
    (W, "tr", "100'den fazla yorum almış makineler", find(("n_reviews", ">", 100))),
    (W, "tr", "dayanıklılığı en çok övülen çamaşır makinesi", find(best="durability")),
    (R, "tr", "yorumlarda en sağlam denilen buzdolabı", find(best="durability")),
    (W, "tr", "servis şikayeti en az olan makine", find(best="service", low=True)),
    (R, "tr", "arıza şikayeti hiç olmayan buzdolabı",
     one_of(find(("service", "<=", 0)), find(best="service", low=True))),
    (R, "tr", "uzun vadede en hesaplı dolap hangisi", find(best="tco_tl", low=True)),
    (W, "tr", "toplam maliyeti 35 bini geçmeyen makine", find(("tco_tl", "<=", 35000))),
    (W, "tr", "12 senede en çok para yakan makine", find(best="tco_tl")),
    (R, "tr", "enerji sınıfı D olan dolaplar", find(energy="D")),
    (R, "tr", "C sınıfı en ucuz buzdolabı", find(energy="C", best="price_tl", low=True)),
    (W, "tr", "A sınıfı olmayan makine var mı", find(energy="BCDEFG")),
    (R, "tr", "F sınıfı almak istemiyorum, 30 bin altı öner", one_of(find(("price_tl", "<", 30000), energy="ABCDEG"),
                                                                       find(("price_tl", "<", 30000), energy="ABCDE"))),
    (R, "tr", "kullanıcı puanı en yüksek Bosch dolap", find(brands="bosch", best="rated")),
    (W, "tr", "4.8 ve üzeri puanlı en ucuz makine", find(("rating", ">=", 4.8), best="price_tl", low=True)),
    (R, "tr", "puanı 4'ün altında olanlar hangileri", find(("rating", "<", 4))),
    (R, "tr", "Siemens KG55NCWE0N nasıl", model("KG55NCWE0N")),
    (W, "tr", "Regal CMI 71101 almaya değer mi", model("CMI 71101")),
    (W, "tr", "Grundig GNWM 81612 ile Altus AL CM 81050'yi karşılaştır", model("GNWM 81612", "AL CM 81050")),
    (R, "tr", "Vestel Nf 52111 mi Beko 970471 mi", model("NF 52111", "970471")),
    (W, "tr", "Miele WWD120 var mı", no_products),
    (R, "tr", "Arçelik 570471 fiyatı ne kadar", model("570471")),
    (W, "tr", "1200 devir 9 kg makine", find(("capacity", "=", 9), named="1200 devir")),
    (W, "tr", "wifi özellikli çamaşır makinesi", find(named="wifi")),
    (R, "tr", "no frost 40 bin altı en iyi buzdolabı", find(("price_tl", "<", 40000), named="no frost")),
    (R, "tr", "kombi tipi buzdolabı öner", one_of(find(named="kombi"), find(named="kombi tipi"))),
    (R, "tr", "inox renk dolap var mı", find(named="inox")),
    (W, "tr", "buharlı yıkama yapan makine", one_of(find(named="buhar"), find(named="buharlı"))),
    (W, "tr", "inverter motorlu en ucuz makine", find(named="inverter", best="price_tl", low=True)),
    (R, "tr", "çift kapılı en ucuz dolap", find(named="çift kapılı", best="price_tl", low=True)),
    (W, "tr", "kargo ücreti ne kadar", no_products),
    (R, "tr", "eski buzdolabımı alıyor musunuz", no_products),
    (W, "tr", "kurulum ücretsiz mi", no_products),
    (R, "tr", "derinliği 65 cm'yi geçmeyen dolap", OPEN_WISH),
    (W, "tr", "stokta var mı", no_products),
    (R, "tr", "hangi mağaza daha güvenilir", no_products),
    (R, "tr", "televizyon önerir misin", no_products),
    (W, "tr", "bugün maç kaçta", no_products),
    (R, "tr", "kurutma makinesi satıyor musunuz", no_products),
    (R, "tr", "bana fıkra anlat", no_products),
    (R, "tr", "skoru nasıl hesaplıyorsunuz", SCORE),
    (W, "tr", "birinci makine niye birinci", SCORE),
    (R, "tr", "puanlama neye göre yapılıyor", SCORE),
    (R, "tr", "hangisi daha çok elektrik yakar, dolap mı makine mi", both(reply_has("271"), reply_has("108"))),
    (W, "tr", "çamaşır makinesi mi buzdolabı mı daha pahalı oluyor", reply_has("ortanca", products=False)),
    (W, "tr", "3 kişilik aileyiz 25 bin bütçemiz var", both(find(("price_tl", "<=", 25000)), LEFT_OUT)),
    (R, "tr", "yeni evleniyoruz, orta boy bir dolap bakıyoruz", LEFT_OUT),
    (W, "tr", "yaşlı babam için basit bir makine", LEFT_OUT),
    (R, "tr", "mutfağım küçük, dar bir dolap lazım", OPEN_WISH),
    (W, "tr", "bebeğim var çok çamaşır çıkıyor, büyük bir şey olsun",
     one_of(find(best="capacity"), find(("capacity", ">=", 10)), find(("capacity", ">=", 9)), LEFT_OUT)),
    (R, "tr", "çok para vermek istemiyorum ama iyi olsun",
     one_of(find(), find(best="price_tl", low=True), LEFT_OUT)),
    (W, "tr", "gece çalıştıracağım, sessiz ve 30 bin altı", find(("price_tl", "<", 30000), best="noise_db", low=True)),
    (R, "tr", "elektriği az yaksın, 500 litre üstü olsun", find(("capacity", ">", 500), best="annual_kwh", low=True)),
    (W, "tr", "hem ucuz hem az su harcayan makine",
     one_of(find(best="water_l_per_cycle", low=True), find(best="price_tl", low=True))),
    (R, "tr", "Bosch veya Siemens, 450 litre üstü, 60 bin altı",
     find(("capacity", ">", 450), ("price_tl", "<", 60000), brands="bosch siemens")),
    (W, "tr", "Altus hariç 18 bin altı makineler", find(("price_tl", "<", 18000), no_brands="altus")),
    (W, "tr", "LG, 9 kilo ve üstü, en sessizi", find(("capacity", ">=", 9), brands="lg", best="noise_db", low=True)),
    (R, "tr", "Dijitsu iyi marka mı", one_of(no_products, find(brands="dijitsu"))),
    (W, "tr", "en düşük skorlu makine hangisi", find(best="score", low=True)),
    (R, "tr", "kullanıcıların en az beğendiği dolap", find(best="rated", low=True)),
    (R, "en", "Which fridge uses the least electricity?", find(best="annual_kwh", low=True)),
    (W, "en", "washing machine under 20000 TL with at least 8 kg", find(("price_tl", "<", 20000), ("capacity", ">=", 8))),
    (W, "en", "Which washing machine has the longest warranty?", find(best="warranty_years")),
    (R, "en", "Do you deliver to Ankara?", no_products),
    (R, "en", "no frost fridge above 500 litres", find(("capacity", ">", 500), named="no frost")),
    (W, "de", "Welche Waschmaschine verbraucht am wenigsten Wasser?", find(best="water_l_per_cycle", low=True)),
    (R, "de", "Kühlschrank unter 30.000 TL, am besten bewertet",
     one_of(find(("price_tl", "<", 30000), best="rated"), find(("price_tl", "<", 30000)))),
    (W, "de", "Samsung oder LG, was ist besser?", find(brands="samsung lg")),
    (R, "de", "Welcher Kühlschrank hat die meisten Bewertungen?", one_of(find(best="n_reviews"), find(best="rating_count"))),
    (W, "de", "Wie wird der Score berechnet?", SCORE),
)

CASES_100 = tuple(Case(f"n{i:03d}", category, lang, message, check)
                  for i, (category, lang, message, check) in enumerate(QUESTIONS, 1))
