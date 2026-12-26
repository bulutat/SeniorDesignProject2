"""User study: do the explanations help people understand the score (docs/kullanici-calismasi.md)?

`greenchoice study-pairs` picks eight product pairs from the build output and freezes everything the
screen shows in calisma.json, so all participants see the same scores even if the site changes.
`greenchoice study-tool` serves the whole session on 127.0.0.1: consent, questions, both conditions.

Answers are written once, at the end. A participant who stops leaves nothing behind. No name or
contact detail is asked for.
"""

from __future__ import annotations

import itertools
import json
import threading
from pathlib import Path

import numpy as np
import pandas as pd

from greenchoice.config import categories_config, criteria_ids
from greenchoice.preprocess.text import tr_lower
from greenchoice.product_labels import model_groups
from greenchoice.scoring.weighted import WeightedScorer, is_low_data

STUDY = "calisma.json"
PAIRS_PER_SET = 2           # per category, so four tasks in each condition
GAP = (3.0, 10.0)           # score difference: the choice should not be obvious
CLEAR = 2.0                 # points by which the main reason leads the second one
SIZE = 0.2                  # largest capacity difference inside a pair
UNKNOWN = "bilmiyorum"
# condition S = score only, A = score with explanation; (condition, set) in the order seen
GROUPS = {1: (("S", 1), ("A", 2)), 2: (("S", 2), ("A", 1)), 3: (("A", 1), ("S", 2)), 4: (("A", 2), ("S", 1))}
FIRST_GROUP = {"A": 1, "B": 3, "deneme": 1}  # two researchers start at different ends
ITEMS = {
    "K1": "Skorun nasıl oluştuğunu anladım.",
    "K2": "Bir ürünün neden daha yüksek puan aldığını kendi cümlelerimle anlatabilirim.",
    "K3": "Gösterilen bilgiler karar vermem için yeterliydi.",
    "K4": "Gösterilen bilgiler karar vermemi kolaylaştırdı.",
    "K5": "Sistemin puanlarına güvenirim.",
    "K6": "Sistemin puanı kendi değerlendirmemle çelişseydi, puanı sorgulardım.",
    "K7": "Bu sistemi gerçek bir alışverişte kullanmak isterim.",
}
AGES = ("18–24", "25–34", "35–49", "50+")
PREFERENCES = ("Yalnızca skor", "Skor ve açıklama", "Fark etmez")
COLUMNS = ["katilimci", "grup", "kosul", "sira", "gorev", "cift_id", "secim", "eminlik", "anlama_cevap",
           "anlama_dogru", *ITEMS, "tercih", "acik_1", "acik_2", "yas_araligi", "beyaz_esya", "enerji_dikkat"]


def _candidates(rows: pd.DataFrame, points: np.ndarray) -> list[dict]:
    """Every pair of one category that follows the rules; `high` is the row with the higher score."""
    found = []
    ids = criteria_ids()
    for i, j in itertools.combinations(range(len(rows)), 2):
        high, low = (i, j) if rows["score"][i] > rows["score"][j] else (j, i)
        gap = rows["score"][high] - rows["score"][low]
        size = rows["capacity"][[i, j]]
        if not GAP[0] <= gap <= GAP[1] or size.max() - size.min() > SIZE * size.max():
            continue
        if tr_lower(rows["brand"][i]) == tr_lower(rows["brand"][j]):
            continue
        lead = points[high] - points[low]
        order = np.argsort(-lead)
        if lead[order[0]] - lead[order[1]] < CLEAR:
            continue
        found.append({"high": high, "low": low, "main": ids[order[0]],
                      "others": [ids[order[1]], ids[order[-1]]],  # next best reason, and the worst one
                      "dearer": rows["price_tl"][high] > rows["price_tl"][low]})
    return found


def _draw(candidates: list[dict], models: pd.Series, rng: np.random.Generator) -> list[dict]:
    """2 x PAIRS_PER_SET pairs: no model twice, two different main reasons in each set, and at least
    one pair in each set where the higher score costs more."""
    for _ in range(2000):
        chosen, used = [], set()
        for number in range(2):
            part: list[dict] = []
            for k in rng.permutation(len(candidates)):
                pair = candidates[k]
                both = {models[pair["high"]], models[pair["low"]]}
                if both & used or pair["main"] in [p["main"] for p in part]:
                    continue
                part.append({**pair, "set": number + 1})
                used |= both
                if len(part) == PAIRS_PER_SET:
                    break
            if len(part) == PAIRS_PER_SET and any(p["dearer"] for p in part):
                chosen += part
        if len(chosen) == 2 * PAIRS_PER_SET:
            return chosen
    raise ValueError("kurallara uyan yeterli ürün çifti bulunamadı")


def build_study(features: pd.DataFrame, scores: pd.DataFrame, products: pd.DataFrame, seed: int) -> dict:
    cfg = categories_config()
    scorer, ids, rng = WeightedScorer(cfg), criteria_ids(), np.random.default_rng(seed)
    table = features.merge(scores[["product_id", "score", "label", "explanations_json"]], on="product_id")
    table["model"] = table["product_id"].map(model_groups(products))
    # Only products whose whole explanation rests on their own data
    usable = table[(table["imputed"].fillna("") == "") & table["capacity"].notna()
                   & table["energy_class"].notna() & ~table["n_reviews"].map(lambda n: is_low_data(n, cfg))]

    def card(row: dict, points: dict[str, float], weights: dict[str, float]) -> dict:
        texts = json.loads(row["explanations_json"])
        return {"id": row["product_id"], "name": row["name"], "price": float(row["price_tl"]),
                "capacity": float(row["capacity"]), "unit": "L" if row["category"] == "refrigerator" else "kg",
                "energy_class": row["energy_class"], "score": float(row["score"]), "label": row["label"],
                "criteria": [{"id": c, "points": round(points[c], 1), "max": round(100 * weights[c], 1)}
                             for c in ids],
                "texts": [{"direction": t["direction"], "text": t["text"]} for t in texts]}

    pairs, taken = [], set()
    for category in cfg["categories"]:
        rows = usable[usable["category"] == category].sort_values("product_id").reset_index(drop=True)
        weights = scorer.weights_for(category)
        records = rows.to_dict("records")
        points = [scorer.points(r) for r in records]
        matrix = np.array([[p[c] for c in ids] for p in points]).reshape(-1, len(ids))
        drawn = _draw(_candidates(rows, matrix), rows["model"], rng)
        first = rng.permutation([True, False] * PAIRS_PER_SET)  # higher score on the left in half of them
        for left_is_high, pair in zip(first, drawn, strict=True):
            sides = [pair["high"], pair["low"]] if left_is_high else [pair["low"], pair["high"]]
            taken |= {rows["model"][k] for k in sides}
            options = [pair["main"], *pair["others"]]
            pairs.append({"category": category, "set": pair["set"],
                          "products": [card(records[k], points[k], weights) for k in sides],
                          "higher": 0 if left_is_high else 1, "correct": pair["main"],
                          "options": [options[k] for k in rng.permutation(3)] + [UNKNOWN]})
    pairs.sort(key=lambda p: p["set"])  # stable: fridges first inside each set
    for number, pair in enumerate(pairs, 1):
        pair["id"] = f"C{number}"
    spare = usable[~usable["model"].isin(taken)].sort_values("product_id")
    if spare.empty:
        raise ValueError("örnek kart için ürün kalmadı")
    example = spare.iloc[int(rng.integers(len(spare)))].to_dict()
    return {"seed": seed, "pairs": pairs,
            "example": card(example, scorer.points(example), scorer.weights_for(example["category"])),
            "criteria": {c: cfg["criteria"][c]["name"] for c in ids},
            "categories": {c: v["name"] for c, v in cfg["categories"].items()}}


def write_study(study: dict, out_dir: Path) -> dict:
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ValueError(f"{out_dir} boş değil; çalışma başladıysa çiftler değişmemeli")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / STUDY).write_text(json.dumps(study, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = []
    for p in study["pairs"]:
        x, y = p["products"]
        rows.append({"cift_id": p["id"], "set": p["set"], "kategori": study["categories"][p["category"]],
                     "x": x["name"], "x_skor": x["score"], "x_fiyat": x["price"],
                     "y": y["name"], "y_skor": y["score"], "y_fiyat": y["price"],
                     "ana_neden": study["criteria"][p["correct"]]})
    pd.DataFrame(rows).to_csv(out_dir / "ciftler.csv", index=False, encoding="utf-8-sig")
    return {"pairs": len(rows), "seed": study["seed"], "out_dir": str(out_dir),
            "main_reasons": pd.Series([r["ana_neden"] for r in rows]).value_counts().to_dict()}


def _scale(value, what: str) -> int:
    if isinstance(value, bool) or value not in (1, 2, 3, 4, 5):
        raise ValueError(f"{what}: 1 ile 5 arasında bir cevap gerekiyor")
    return int(value)


def _one_of(value, allowed, what: str) -> str:
    if value not in allowed:
        raise ValueError(f"{what}: cevap eksik")
    return value


def task_order(study: dict, group: int) -> list[dict]:
    return [{"condition": condition, "pairs": [p["id"] for p in study["pairs"] if p["set"] == number]}
            for condition, number in GROUPS[group]]


def answer_rows(study: dict, participant: str, group: int, answers: dict, items=tuple(ITEMS),
                short: bool = False) -> pd.DataFrame:
    """One row per task. The short online form asks fewer statements, and neither certainty nor the
    energy question; those cells stay empty."""
    if answers.get("consent") is not True:
        raise ValueError("onam verilmeden kayıt yapılmaz")
    pairs = {p["id"]: p for p in study["pairs"]}
    once = {"tercih": _one_of(answers.get("preference"), PREFERENCES, "Tercih"),
            "acik_1": " ".join(str(answers.get("open_1") or "").split()),
            "acik_2": " ".join(str(answers.get("open_2") or "").split()),
            "yas_araligi": _one_of(answers.get("age"), AGES, "Yaş aralığı"),
            "beyaz_esya": _one_of(answers.get("bought"), ("Evet", "Hayır"), "Beyaz eşya"),
            "enerji_dikkat": "" if short else _scale(answers.get("energy"), "Enerji sınıfı")}
    rows = []
    for place, part in enumerate(task_order(study, group), 1):
        given = (answers.get("ratings") or {}).get(part["condition"]) or {}
        ratings = {k: _scale(given.get(k), k) if k in items else "" for k in ITEMS}
        for task, pair_id in enumerate(part["pairs"], 1):
            pair, answer = pairs[pair_id], (answers.get("tasks") or {}).get(pair_id) or {}
            reason = _one_of(answer.get("reason"), pair["options"], f"{pair_id} nedeni")
            rows.append({"katilimci": participant, "grup": group, "kosul": part["condition"], "sira": place,
                         "gorev": task, "cift_id": pair_id,
                         "secim": _one_of(answer.get("choice"), [p["id"] for p in pair["products"]],
                                          f"{pair_id} seçimi"),
                         "eminlik": "" if short else _scale(answer.get("sure"), f"{pair_id} eminlik"),
                         "anlama_cevap": reason, "anlama_dogru": int(reason == pair["correct"]),
                         **ratings, **once})
    return pd.DataFrame(rows, columns=COLUMNS).astype(str)


class StudySessions:
    """One researcher's results file; the page server of nlp/label_tool.py serves it."""

    def __init__(self, folder: Path, who: str):
        source = folder / STUDY
        if not source.exists():
            raise ValueError(f"{source} bulunamadı; önce `greenchoice study-pairs` çalıştırın")
        self.study = json.loads(source.read_text(encoding="utf-8"))
        self.who, self.page, self.lock = who, PAGE, threading.Lock()
        self.path = folder / f"sonuclar_{who}.csv"
        if self.path.exists():
            self.table = pd.read_csv(self.path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
            if list(self.table.columns) != COLUMNS:
                raise ValueError(f"{self.path.name}: kolonlar beklendiği gibi değil")
        else:
            self.table = pd.DataFrame(columns=COLUMNS)
            self.table.to_csv(self.path, index=False, encoding="utf-8-sig")

    def done(self) -> int:
        return int(self.table["katilimci"].nunique())

    def status(self) -> str:
        return f"{self.done()} katılımcı kayıtlı"

    def _next(self) -> tuple[str, int]:
        prefix = "D" if self.who == "deneme" else self.who
        return f"{prefix}{self.done() + 1:02d}", (FIRST_GROUP[self.who] - 1 + self.done()) % 4 + 1

    def payload(self) -> dict:
        participant, group = self._next()
        pairs = [{k: v for k, v in p.items() if k != "correct"} for p in self.study["pairs"]]
        return {**self.study, "pairs": pairs, "participant": participant, "group": group,
                "trial": self.who == "deneme", "order": task_order(self.study, group), "items": ITEMS,
                "ages": AGES, "preferences": PREFERENCES, "unknown": UNKNOWN}

    def save(self, participant: str, answers: dict, note: str = "") -> int:
        with self.lock:
            expected, group = self._next()
            if participant != expected:
                raise ValueError(f"{participant} zaten kayıtlı ya da sırası değil (sıradaki {expected})")
            table = pd.concat([self.table, answer_rows(self.study, participant, group, answers)], ignore_index=True)
            draft = self.path.with_name(self.path.stem + ".kaydediliyor.csv")
            table.to_csv(draft, index=False, encoding="utf-8-sig")
            try:
                draft.replace(self.path)
            except PermissionError as exc:
                draft.unlink(missing_ok=True)
                raise ValueError("Kaydedilemedi. Sonuç dosyası Excel'de açıksa kapatıp yeniden deneyin.") from exc
            self.table = table
            return self.done()


PAGE = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GreenChoice kullanıcı çalışması</title>
<style>
  :root { --ink:#15211a; --muted:#4c5b52; --line:#d5dfd8; --tint:#eef4f0; --accent:#0f3d2b; --good:#1f6a40; --bad:#a83222; }
  * { box-sizing:border-box; }
  body { margin:0; font:16px/1.5 system-ui, "Segoe UI", sans-serif; color:var(--ink); background:#fff; }
  header { border-bottom:1px solid var(--line); padding:12px 20px; display:flex; gap:16px; align-items:center; }
  header b { font-size:18px; } header span { color:var(--muted); flex:1; }
  main { max-width:980px; margin:24px auto 60px; padding:0 16px; }
  h1 { font-size:24px; line-height:1.25; margin:0 0 12px; outline:none; } h2 { font-size:17px; margin:0 0 8px; line-height:1.35; }
  .narrow { max-width:680px; }
  .pair { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  .card { border:1px solid var(--line); border-radius:10px; padding:16px; }
  .letter { color:var(--muted); font-weight:600; }
  .facts { color:var(--muted); margin:0 0 12px; }
  .score { display:flex; align-items:baseline; gap:10px; } .score strong { font-size:38px; line-height:1; }
  .tag { font-weight:600; } .recommended { color:var(--good); } .not_recommended { color:var(--bad); } .neutral { color:var(--muted); }
  table { width:100%; border-collapse:collapse; margin:14px 0 8px; font-size:15px; }
  th, td { text-align:left; padding:5px 0; border-top:1px solid var(--line); font-weight:400; }
  td { text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; } thead th { color:var(--muted); font-size:14px; }
  ul { margin:8px 0 0; padding-left:20px; } li { margin:4px 0; }
  fieldset { border:0; padding:0; margin:22px 0 0; } legend { font-weight:600; padding:0; margin-bottom:8px; }
  .options { display:flex; gap:8px; flex-wrap:wrap; }
  .options label { border:1px solid #9fb0a7; border-radius:7px; padding:9px 14px; cursor:pointer; min-width:48px; text-align:center; }
  .options label:has(:checked) { background:var(--accent); border-color:var(--accent); color:#fff; }
  .options label:has(:focus-visible) { outline:3px solid #4a74b8; outline-offset:2px; }
  .options input { position:absolute; opacity:0; width:1px; height:1px; }
  .ends { display:flex; justify-content:space-between; max-width:300px; color:var(--muted); font-size:14px; margin-top:4px; }
  .check { display:flex; gap:10px; align-items:flex-start; margin:18px 0; font-weight:600; } .check input { width:20px; height:20px; margin-top:2px; }
  textarea { width:100%; min-height:80px; font:inherit; padding:8px 10px; border:1px solid #9fb0a7; border-radius:7px; }
  button { font:inherit; padding:11px 20px; border-radius:7px; border:1px solid #9fb0a7; background:#fff; color:var(--ink); cursor:pointer; }
  .primary { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; margin-top:24px; }
  button:focus-visible, textarea:focus-visible, .check input:focus-visible { outline:3px solid #4a74b8; outline-offset:2px; }
  #msg { color:var(--bad); font-weight:600; min-height:24px; margin:10px 0 0; } .note { color:var(--muted); }
  .trial { background:#fff3cd; padding:8px 20px; }
  @media (max-width:720px) { .pair { grid-template-columns:1fr; } }
</style>
</head>
<body>
<header><b>GreenChoice</b><span id="step"></span><button type="button" id="quit" hidden>Çalışmayı bırak</button></header>
<div class="trial" id="trial" hidden>Deneme kaydı: bu cevaplar sonuçlara katılmaz.</div>
<main><div id="view"></div><p id="msg" role="alert"></p></main>
<script>
"use strict";
const $ = id => document.getElementById(id);
const LABELS = {recommended:"Önerilir", neutral:"Nötr", not_recommended:"Önerilmez"};
let data, state;
const KEY = "greenchoice-study";
const keep = () => sessionStorage.setItem(KEY, JSON.stringify(state));

function el(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "class") node.className = v; else if (k in node) node[k] = v; else node.setAttribute(k, v);
  }
  node.append(...children.filter(c => c !== null));
  return node;
}
const number = (v, digits) => v.toLocaleString("tr-TR", {minimumFractionDigits:digits, maximumFractionDigits:digits});

// One question with buttons. get/set read and write the answer in the state.
function choices(name, title, options, value, set, ends) {
  const box = el("div", {class:"options"});
  for (const [v, text] of options) {
    const input = el("input", {type:"radio", name, checked:value === v});
    input.addEventListener("change", () => { set(v); keep(); $("msg").textContent = ""; });
    box.append(el("label", {}, input, text));
  }
  return el("fieldset", {}, el("legend", {}, title), box,
    ends ? el("div", {class:"ends"}, el("span", {}, ends[0]), el("span", {}, ends[1])) : null);
}
const five = [1,2,3,4,5].map(n => [n, String(n)]);
const AGREE = ["1: Kesinlikle katılmıyorum", "5: Kesinlikle katılıyorum"];

function card(p, letter, explained) {
  const box = el("section", {class:"card"});
  if (letter) box.append(el("div", {class:"letter"}, "Ürün " + letter));
  box.append(el("h2", {}, p.name),
    el("p", {class:"facts"}, number(p.price, 0) + " TL · " + number(p.capacity, 0) + " " + p.unit + " · Enerji sınıfı " + p.energy_class),
    el("div", {class:"score"}, el("strong", {}, number(p.score, 1)), el("span", {}, "/ 100"),
      el("span", {class:"tag " + p.label}, LABELS[p.label])));
  if (explained) {
    const body = el("tbody");
    for (const c of p.criteria)
      body.append(el("tr", {}, el("th", {scope:"row"}, data.criteria[c.id]), el("td", {}, number(c.points, 1) + " / " + number(c.max, 0))));
    box.append(el("table", {}, el("thead", {}, el("tr", {}, el("th", {scope:"col"}, "Kriter"),
      el("th", {scope:"col", style:"text-align:right"}, "Aldığı puan / en fazla"))), body));
    if (p.texts.length) box.append(el("ul", {}, ...p.texts.map(t => el("li", {}, t.text))));
  }
  return box;
}

const next = (text, action) => {
  const button = el("button", {type:"button", class:"primary"}, text);
  button.addEventListener("click", action);
  return button;
};
function need(missing) {
  $("msg").textContent = missing ? "Devam etmek için bütün soruları cevaplayın." : "";
  return !missing;
}
const forward = ok => { if (need(!ok)) { state.step++; keep(); show(); } };
const heading = text => el("h1", {tabIndex:-1}, text);

const screens = {
  start: () => [heading("Oturum hazır"),
    el("p", {}, "Katılımcı " + data.participant + ", grup " + data.group + "."),
    el("p", {class:"note"}, "Araştırmacı için: Bilgisayarı katılımcıya verin. Yönlendirme yapmayın, yalnızca ekranla ilgili teknik soruları cevaplayın."),
    next("Oturumu başlat", () => forward(true))],
  consent: () => {
    const box = el("input", {type:"checkbox", checked:state.consent === true});
    box.addEventListener("change", () => { state.consent = box.checked; keep(); });
    return [heading("Çalışma hakkında bilgi"),
      el("p", {}, "Bu çalışma, MEF Üniversitesi COMP 492 bitirme projesi kapsamında geliştirilen GreenChoice ürün değerlendirme prototipinin anlaşılabilirliğini ölçmek için yapılmaktadır."),
      el("p", {}, "Yaklaşık 20 dakika sürecek. Ekranda gösterilen ürünler arasında seçim yapıp kısa sorular cevaplayacaksınız. Değerlendirilen siz değil, sistemdir."),
      el("p", {}, "Adınız veya iletişim bilginiz kaydedilmez, cevaplarınız yalnızca toplu olarak raporlanır. Lütfen yazılı cevaplarda kendinizi veya başkasını tanıtan bilgi vermeyin."),
      el("p", {}, "Katılım gönüllüdür. İstediğiniz anda, gerekçe göstermeden sağ üstteki \"Çalışmayı bırak\" düğmesiyle bırakabilirsiniz; o zaman cevaplarınız kaydedilmez. Cevaplar isimsiz olduğu için çalışma bittikten sonra sizinkiler bulunup silinemez."),
      el("p", {}, "Proje ekibi: Atahan Bulut, Ali Rubar Kal. Danışman: Tuna Çakar."),
      el("label", {class:"check"}, box, "18 yaşından büyüğüm, bilgilendirmeyi okudum ve katılmayı kabul ediyorum."),
      next("Devam", () => { if (state.consent === true) forward(true); else $("msg").textContent = "Devam etmek için onay kutusunu işaretleyin."; })];
  },
  before: () => [heading("Önce üç kısa soru"),
    choices("age", "Yaş aralığınız", data.ages.map(a => [a, a]), state.age, v => state.age = v),
    choices("bought", "Son 3 yılda beyaz eşya aldınız mı veya alımına katıldınız mı?", [["Evet","Evet"],["Hayır","Hayır"]], state.bought, v => state.bought = v),
    choices("energy", "Alışverişte enerji sınıfına ne kadar dikkat edersiniz?", five, state.energy, v => state.energy = v, ["1: Hiç", "5: Çok"]),
    next("Devam", () => forward(state.age && state.bought && state.energy))],
  intro: () => [heading("GreenChoice nedir?"),
    el("p", {}, "GreenChoice, beyaz eşyaları enerji, uzun vadeli maliyet, dayanıklılık, servis, fiyat ve kullanıcı yorumlarına göre 100 üzerinden puanlar. Yüksek puan daha iyidir. Örnek bir ürün kartı:"),
    card(data.example, null, false),
    el("p", {}, "Şimdi iki bölüm göreceksiniz. Her bölümde 4 kez iki ürün arasında seçim yapacaksınız. Ürünlerin aynı ihtiyaca uygun olduğunu ve birini gerçekten satın alacağınızı düşünün."),
    next("Başla", () => forward(true))],
  task: s => {
    const pair = data.pairs.find(p => p.id === s.pair), a = state.tasks[pair.id] ||= {};
    const high = ["X'in", "Y'nin"][pair.higher];
    return [heading("Hangi ürünü seçerdiniz?"),
      el("div", {class:"pair"}, ...pair.products.map((p, i) => card(p, "XY"[i], s.condition === "A"))),
      choices("choice", "1. Hangi ürünü seçerdiniz?", pair.products.map((p, i) => [p.id, "Ürün " + "XY"[i]]), a.choice, v => a.choice = v),
      choices("sure", "2. Kararınızdan ne kadar eminsiniz?", five, a.sure, v => a.sure = v, ["1: Hiç emin değilim", "5: Çok eminim"]),
      choices("reason", "3. Ürün " + high + " skoru daha yüksek. Bunun ana nedeni sizce nedir?",
        pair.options.map(o => [o, o === data.unknown ? "Bilmiyorum" : data.criteria[o]]), a.reason, v => a.reason = v),
      next("Devam", () => forward(a.choice && a.sure && a.reason))];
  },
  ratings: s => {
    const r = state.ratings[s.condition] ||= {};
    return [heading("Bu bölüm hakkında ne düşünüyorsunuz?"),
      el("p", {class:"note"}, "Yalnızca az önce gördüğünüz 4 karşılaştırmayı düşünün."),
      ...Object.entries(data.items).map(([k, text]) => choices(k, text, five, r[k], v => r[k] = v, AGREE)),
      next("Devam", () => forward(Object.keys(data.items).every(k => r[k])))];
  },
  after: () => {
    const area = (key, title) => {
      const input = el("textarea", {value:state[key] || "", maxLength:1000});
      input.addEventListener("input", () => { state[key] = input.value; keep(); });
      return el("fieldset", {}, el("label", {}, el("legend", {}, title + " (isteğe bağlı)"), input));
    };
    const send = next("Bitir ve kaydet", async () => {
      if (!need(!state.preference)) return;
      send.disabled = true;
      try {
        const reply = await fetch("/api/save", {method:"POST", headers:{"Content-Type":"application/json"},
          body:JSON.stringify({id:state.participant, cells:state})});
        const body = await reply.json();
        if (!reply.ok) throw new Error(body.error);
        sessionStorage.removeItem(KEY); state.step++; show();
      } catch (e) {
        $("msg").textContent = e instanceof TypeError ? "Kaydedilemedi: program kapanmış. Araştırmacıya haber verin, bu sayfayı kapatmayın." : e.message;
        send.disabled = false;
      }
    });
    return [heading("Son sorular"),
      choices("preference", "Hangi gösterimi tercih edersiniz?", data.preferences.map(p => [p, p]), state.preference, v => state.preference = v),
      area("open_1", "Açıklamalarda anlaşılmayan veya eksik bulduğunuz bir şey oldu mu?"),
      area("open_2", "Bir ürünü seçerken en çok neye baktınız?"), send];
  },
  end: () => [heading("Teşekkür ederiz!"), el("p", {}, "Cevaplarınız kaydedildi. Bilgisayarı araştırmacıya verebilirsiniz."),
    next("Yeni katılımcı", load)],
};

function steps() {
  const list = [{name:"start"}, {name:"consent"}, {name:"before"}, {name:"intro"}];
  data.order.forEach(part => {
    part.pairs.forEach(pair => list.push({name:"task", pair, condition:part.condition}));
    list.push({name:"ratings", condition:part.condition});
  });
  return [...list, {name:"after"}, {name:"end"}];
}
function show() {
  const list = steps(), s = list[state.step];
  $("msg").textContent = "";
  $("view").className = s.name === "task" ? "" : "narrow";
  $("view").replaceChildren(...screens[s.name](s));
  const running = s.name !== "start" && s.name !== "end";
  $("quit").hidden = !running;
  $("step").textContent = running ? "Adım " + state.step + " / " + (list.length - 2) : "";
  window.scrollTo(0, 0);
  $("view").querySelector("h1").focus();
}
async function load() {
  data = await (await fetch("/api/sheet")).json();
  $("trial").hidden = !data.trial;
  const old = JSON.parse(sessionStorage.getItem(KEY) || "null");
  state = old && old.participant === data.participant ? old : {participant:data.participant, step:0, tasks:{}, ratings:{}};
  show();
}
$("quit").addEventListener("click", () => {
  if (!confirm("Çalışmayı bırakmak istiyor musunuz? Cevaplarınız silinir ve kaydedilmez.")) return;
  sessionStorage.removeItem(KEY); load();
});
load().catch(() => { $("msg").textContent = "Çalışma yüklenemedi. Programın açık olduğunu kontrol edin."; });
</script>
</body>
</html>
"""
