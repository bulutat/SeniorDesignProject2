"""Choosing the products to label by hand, and the page to label them on (guideline, section 2).

`greenchoice product-pool` draws the same products for both people and writes one empty sheet per
person plus one file with the facts to judge by. `greenchoice label-products --sheet ...` serves
the page on 127.0.0.1, with the same saving and backup rules as the review page (nlp/label_tool.py).

The page must not lead the person towards the system's own answer. The facts file therefore holds
only what a shopper can see: price, energy, known lifetime cost, ratings and reviews. It never holds
the score, the label, the criteria, their contributions or anything the review analysis found.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from greenchoice.collect.selection import _title_key
from greenchoice.evaluation import LABEL_ORDER, annotator_kappa
from greenchoice.nlp.label_tool import SheetFile
from greenchoice.preprocess.text import tr_lower

ANNOTATORS = ("A", "B")
FACTS = "urunler.json"
POOL = "urun_havuzu.csv"  # who labels which product
BLOCK = 25          # one category at a time, in blocks, so that similar products are compared
FIRST_REVIEWS = 8   # random reviews shown first; the page can open all of them
SHOPS = {"trendyol": "Trendyol", "n11": "n11", "hepsiburada": "Hepsiburada"}


def _compact(text) -> str:
    return re.sub(r"[^0-9a-zçğıöşü]", "", tr_lower(str(text or "")))


def model_groups(products: pd.DataFrame) -> pd.Series:
    """product_id -> group id; listings of one model (same category and brand) share a group.

    Two listings match when the model code of one stands in the title of the other, or when their
    titles are the same up to the size ("Beko CMX 10120 10 kg ..." = "Beko CMX 10120 ...").
    """
    group = {pid: pid for pid in products["product_id"]}

    def root(pid: str) -> str:
        while group[pid] != pid:
            pid = group[pid]
        return pid

    brand = products["brand"].map(lambda b: tr_lower(str(b)))
    for _, rows in products.groupby([products["category"], brand], sort=True):
        items = [(r.product_id, _compact(r.model_code) if pd.notna(r.model_code) else "",
                  _compact(r.name_), _title_key(r.name_))
                 for r in rows.rename(columns={"name": "name_"}).itertuples()]
        for i, (a, code_a, name_a, title_a) in enumerate(items):
            for b, code_b, name_b, title_b in items[i + 1:]:
                if (len(code_a) >= 6 and code_a in name_b) or (len(code_b) >= 6 and code_b in name_a) \
                        or (title_a and title_a == title_b):
                    group[root(b)] = root(a)
    return pd.Series({pid: root(pid) for pid in group}, name="model")


def select_for_labels(products: pd.DataFrame, reviews: pd.DataFrame, per_category: int,
                      min_reviews: int, seed: int) -> pd.DataFrame:
    """Random products with enough reviews, one listing per model, the same number per category.

    The draw does not look at the score or the label, so the sample can be used to test them.
    """
    counts = reviews["product_id"].value_counts()
    enough = products[products["product_id"].map(counts).fillna(0) >= min_reviews]
    # within a model keep the listing with the most reviews
    enough = enough.assign(_n=enough["product_id"].map(counts), _model=enough["product_id"].map(
        model_groups(products))).sort_values(["_n", "product_id"], ascending=[False, True])
    enough = enough.drop_duplicates("_model").sort_values("product_id")
    parts = []
    for category, rows in enough.groupby("category", sort=True):
        if len(rows) < per_category:
            raise ValueError(f"{category}: {len(rows)} uygun ürün var, {per_category} gerekiyor")
        drawn = rows.sample(n=per_category, random_state=seed).reset_index(drop=True)
        parts.append(drawn.assign(block=drawn.index // BLOCK))
    pool = pd.concat(parts).sort_values(["block", "category"], kind="stable")
    # The first block of each category is shared (agreement between the two people);
    # the later blocks go to one person each, in turn.
    pool["annotators"] = pool["block"].map(
        lambda n: ",".join(ANNOTATORS) if n == 0 else ANNOTATORS[(n - 1) % len(ANNOTATORS)])
    return pool[["product_id", "category", "block", "annotators"]].reset_index(drop=True)


def product_sheet(pool: pd.DataFrame, annotator: str, seed: int) -> pd.DataFrame:
    """One person's blocks: the shared ones first, then their own. The order inside a shared block
    differs per person."""
    pool = pool[pool["annotators"].str.split(",").map(lambda names: annotator in names)]
    parts = [rows.sample(frac=1, random_state=seed + ord(annotator) + n)
             for n, (_, rows) in enumerate(pool.groupby(["block", "category"], sort=True))]
    return pd.concat(parts)[["product_id", "category"]].reset_index(drop=True).assign(
        label="", checked="", note="")


def _number(value, unit: str = "", digits: int = 0) -> str | None:
    if pd.isna(value):
        return None
    text = f"{float(value):,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{text} {unit}".strip()


def product_facts(pool: pd.DataFrame, products: pd.DataFrame, reviews: pd.DataFrame, names: dict,
                  lifetimes: dict, seed: int) -> dict:
    """What the page shows: product_id -> title, facts with the category for comparison, reviews."""
    out = {}
    by_id = products.set_index("product_id")
    for row in pool.itertuples():
        p, peers = by_id.loc[row.product_id], products[products["category"] == row.category]
        years = lifetimes[row.category]

        def compare(column: str, unit: str, digits: int = 0, peers=peers) -> str:
            known = pd.to_numeric(peers[column], errors="coerce").dropna()
            if known.empty:
                return ""
            return f"ortanca {_number(known.median(), unit, digits)} ({len(known)} ürün)"

        prices = pd.to_numeric(peers["price_tl"], errors="coerce").dropna()
        low, high = prices.quantile(.25), prices.quantile(.75)
        classes = peers["energy_class"].dropna().value_counts().sort_index()
        size = "kg" if row.category == "washing_machine" else "L"
        energy = None
        if pd.notna(p["energy_class"]):
            official = p.get("energy_source") in ("eprel", "label")
            energy = f"{p['energy_class']} ({'resmî kaynak' if official else 'satıcının beyanı'})"
        rating = None
        if pd.notna(p["rating_avg"]):
            votes = "" if pd.isna(p["rating_count"]) else f" ({_number(p['rating_count'])} oy)"
            rating = f"{_number(p['rating_avg'], digits=1)} / 5{votes}"
        facts = [
            ("Fiyat", _number(p["price_tl"], "TL"), compare("price_tl", "TL")
             + f"; ürünlerin yarısı {_number(low)} – {_number(high)} TL arasında"),
            ("Kapasite", _number(p["capacity"], size), compare("capacity", size)),
            ("Enerji sınıfı", energy, ", ".join(f"{c}: {n}" for c, n in classes.items())),
            ("Yıllık elektrik", _number(p["annual_kwh"], "kWh"), compare("annual_kwh", "kWh")),
            (f"{years} yıllık toplam maliyet", _number(p["tco_tl"], "TL"), compare("tco_tl", "TL")),
            ("Gürültü", _number(p["noise_db"], "dB"), compare("noise_db", "dB")),
            ("Garanti", _number(p["warranty_years"], "yıl"), compare("warranty_years", "yıl")),
            ("Kullanıcı puanı", rating, compare("rating_avg", "", 1)),
        ]
        mine = reviews[reviews["product_id"] == row.product_id].sort_values("review_id")
        mine = mine.sample(frac=1, random_state=seed)
        stars = pd.to_numeric(mine["rating"], errors="coerce").value_counts()
        out[row.product_id] = {
            "name": p["name"], "category": names[row.category], "url": p["url"],
            "shop": SHOPS.get(p["source"], p["source"]),
            "facts": [{"name": n, "value": v, "compare": c} for n, v, c in facts],
            "stars": [int(stars.get(s, 0)) for s in (5, 4, 3, 2, 1)],
            "reviews": [{"stars": None if pd.isna(r.rating) else int(r.rating), "text": r.text}
                        for r in mine.itertuples()],
        }
    return out


def write_pool(products: pd.DataFrame, reviews: pd.DataFrame, categories: dict, out_dir: Path,
               per_category: int = 75, min_reviews: int = 5, seed: int = 491) -> dict:
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ValueError(f"{out_dir} boş değil; etiketleri korumak için üzerine yazılmaz. "
                         "Yeni seçim için başka bir --out-dir verin")
    pool = select_for_labels(products, reviews, per_category, min_reviews, seed)
    facts = product_facts(pool, products, reviews, {k: c["name"] for k, c in categories.items()},
                          {k: c["lifetime_years"] for k, c in categories.items()}, seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / FACTS).write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
    pool.to_csv(out_dir / POOL, index=False)
    sheets = {}
    for name in ANNOTATORS:
        sheet = product_sheet(pool, name, seed)
        sheet.to_csv(out_dir / f"urun_etiket_{name}.csv", index=False, encoding="utf-8-sig")
        sheets[f"sheet_{name}"] = len(sheet)
    return {"products": len(pool), "shared": int((pool["annotators"] == "A,B").sum()), **sheets, "per_category": pool["category"].value_counts().to_dict(),
            "listings_of_the_same_model": int(len(products) - model_groups(products).nunique()),
            "min_reviews": min_reviews, "seed": seed, "out_dir": str(out_dir)}


class ProductSheet(SheetFile):
    """One person's product sheet together with the facts file next to it."""

    key = "product_id"
    needed = ("product_id", "label", "checked", "note")

    def __init__(self, path: Path):
        super().__init__(path)
        facts = path.with_name(FACTS)
        if not facts.exists():
            raise ValueError(f"{facts} bulunamadı; tabloyla aynı klasörde olmalı")
        self.facts = json.loads(facts.read_text(encoding="utf-8"))
        unknown = sorted(set(self.table["product_id"]) - set(self.facts))
        if unknown:
            raise ValueError(f"{facts.name}: bu ürünlerin bilgisi yok: {unknown[:5]}")
        self.page = PAGE

    def payload(self) -> dict:
        return {"sheet": self.path.name, "first_reviews": FIRST_REVIEWS,
                "rows": [{"id": r["product_id"], "label": r["label"], "note": r["note"],
                          "checked": bool(r["checked"].strip()), **self.facts[r["product_id"]]}
                         for r in self.table.to_dict("records")]}

    def save(self, item: str, cells: dict, note: str) -> int:
        label = str(cells.get("label") or "")
        if label not in LABEL_ORDER:
            raise ValueError("Önce Önerilir, Nötr veya Önerilmez seçin.")
        return self.store(item, {"label": label}, note)


DECISIONS = "urun_uzlasma.csv"
TURKISH = {"önerilir": "recommended", "nötr": "neutral", "önerilmez": "not_recommended"}


def _finished(path: Path, name: str, pool: pd.DataFrame) -> pd.DataFrame:
    if not path.exists():
        raise ValueError(f"{path} bulunamadı; iki kişinin tablosu da gerekiyor")
    sheet = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
    mine = pool.loc[pool["annotators"].str.split(",").map(lambda names: name in names), "product_id"]
    if set(sheet["product_id"]) != set(mine) or sheet["product_id"].duplicated().any():
        raise ValueError(f"{path.name}: ürünler {POOL} ile aynı değil")
    rows = sheet[sheet["checked"].str.strip() != ""]
    wrong = sorted(set(rows["label"]) - set(LABEL_ORDER))
    if wrong:
        raise ValueError(f"{path.name}: bilinmeyen etiket {wrong}")
    return rows.assign(annotator=name)[["product_id", "annotator", "label", "note"]]


def collect(sheets_dir: Path, out_dir: Path) -> dict:
    """Two finished sheets -> product_labels.csv (as given), product_gold.csv (one label each) and
    the disagreement file. Nothing is written or reported before both people finished the shared
    products, so that neither sees the other's labels too early."""
    pool = pd.read_csv(sheets_dir / POOL, dtype=str)
    raw = pd.concat([_finished(sheets_dir / f"urun_etiket_{n}.csv", n, pool) for n in ANNOTATORS],
                    ignore_index=True)
    shared = pool.loc[pool["annotators"] == "A,B", "product_id"]
    both = raw[raw["product_id"].isin(shared)]
    missing = {n: int(len(shared) - (both["annotator"] == n).sum()) for n in ANNOTATORS}
    if any(missing.values()):
        raise ValueError(f"ortak ürünler henüz bitmedi, eksik sayısı: {missing}")

    wide = both.pivot(index="product_id", columns="annotator", values="label").loc[shared]
    differ = wide[wide["A"] != wide["B"]].reset_index()
    names = json.loads((sheets_dir / FACTS).read_text(encoding="utf-8"))
    path = sheets_dir / DECISIONS
    decided = {}
    if path.exists():
        old = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        decided = dict(zip(old["product_id"], old["decision"], strict=True))
    differ["decision"] = [decided.get(pid, "").strip() for pid in differ["product_id"]]
    final = differ["decision"].map(lambda d: TURKISH.get(tr_lower(d), d))
    wrong = sorted(set(final) - set(LABEL_ORDER) - {""})
    if wrong:
        raise ValueError(f"{path.name}: decision önerilir, nötr veya önerilmez olmalı: {wrong}")
    turkish = {v: k for k, v in TURKISH.items()}
    differ.assign(name=[names[p]["name"] for p in differ["product_id"]], A=differ["A"].map(turkish),
                  B=differ["B"].map(turkish))[["product_id", "name", "A", "B", "decision"]].to_csv(
        path, index=False, encoding="utf-8-sig")

    agreed = wide[wide["A"] == wide["B"]]["A"].rename("label").reset_index().assign(source="agreed")
    settled = pd.DataFrame({"product_id": differ["product_id"], "label": final, "source": "decided"})
    single = raw[~raw["product_id"].isin(shared)]
    single = single.assign(source="single_" + single["annotator"])
    gold = pd.concat([agreed, settled[settled["label"] != ""], single])[["product_id", "label", "source"]]
    out_dir.mkdir(parents=True, exist_ok=True)
    raw.to_csv(out_dir / "product_labels.csv", index=False)
    gold.to_csv(out_dir / "product_gold.csv", index=False)
    kappa = annotator_kappa(both, "A", "B")
    return {"shared": len(shared), "same_label": round(float((wide["A"] == wide["B"]).mean()), 3),
            "opposite": int((wide["A"].map(LABEL_ORDER) - wide["B"].map(LABEL_ORDER)).abs().eq(2).sum()),
            "kappa_quadratic": None if pd.isna(kappa) else round(float(kappa), 3),
            "undecided": int((final == "").sum()), "decisions_file": str(path),
            "single": single["annotator"].value_counts().to_dict(), "gold_products": len(gold),
            "gold_labels": gold["label"].value_counts().to_dict()}


PAGE = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GreenChoice ürün etiketleme</title>
<style>
  :root { --ink:#1d2b24; --muted:#5d6b64; --line:#d7dfda; --bg:#f4f7f5; --green:#2f7d55; --red:#b4443a; --grey:#56645d; }
  * { box-sizing:border-box; }
  body { margin:0; font:16px/1.5 system-ui, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg); padding-bottom:150px; }
  header { position:sticky; top:0; z-index:2; background:#fff; border-bottom:1px solid var(--line);
           padding:10px 20px; display:flex; gap:16px; align-items:center; }
  header h1 { font-size:17px; margin:0; }
  .bar { flex:1; height:8px; background:var(--line); border-radius:4px; overflow:hidden; }
  .bar > div { height:100%; background:var(--green); width:0; }
  main { max-width:900px; margin:18px auto; padding:0 16px; }
  .card { background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px 20px; margin-bottom:14px; }
  .meta { color:var(--muted); font-size:14px; display:flex; justify-content:space-between; gap:12px; }
  h2 { font-size:20px; margin:4px 0; line-height:1.35; } h3 { font-size:16px; margin:0 0 8px; }
  a { color:#22628f; }
  table { width:100%; border-collapse:collapse; margin-top:10px; }
  th, td { text-align:left; padding:6px 8px 6px 0; border-top:1px solid var(--line); vertical-align:top; }
  th { font-size:14px; color:var(--muted); font-weight:500; }
  td.v { font-weight:600; } td.c { color:var(--muted); font-size:14px; } .unknown { color:var(--muted); font-weight:400; }
  .stars { display:flex; gap:14px; flex-wrap:wrap; font-size:14px; color:var(--muted); margin-bottom:6px; }
  .review { border-top:1px solid var(--line); padding:8px 0; white-space:pre-wrap; overflow-wrap:anywhere; }
  .review b { margin-right:8px; white-space:nowrap; }
  button { font:inherit; padding:8px 14px; border-radius:7px; border:1px solid #9fb0a7; background:#fff; cursor:pointer; }
  button:focus-visible, input:focus-visible { outline:3px solid #7fb2d6; outline-offset:1px; }
  footer { position:fixed; bottom:0; left:0; right:0; background:#fff; border-top:1px solid var(--line); padding:10px 16px; }
  .row { max-width:900px; margin:0 auto 8px; display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
  .row:last-child { margin-bottom:0; }
  #labels button { min-width:130px; font-weight:600; }
  #labels .on[data-v=recommended] { background:var(--green); border-color:var(--green); color:#fff; }
  #labels .on[data-v=neutral] { background:var(--grey); border-color:var(--grey); color:#fff; }
  #labels .on[data-v=not_recommended] { background:var(--red); border-color:var(--red); color:#fff; }
  .primary { background:var(--ink); border-color:var(--ink); color:#fff; font-weight:600; }
  #note { flex:1; min-width:180px; } input { font:inherit; padding:7px 10px; border:1px solid #9fb0a7; border-radius:6px; }
  #jump { width:76px; } #msg { font-weight:600; } #msg.err { color:var(--red); } #msg.ok { color:var(--green); }
  summary { cursor:pointer; font-weight:600; } li { margin:4px 0; }
</style>
</head>
<body>
<header><h1 id="title">Ürün etiketleme</h1><div class="bar"><div id="bar"></div></div><span id="count"></span></header>
<main>
  <details class="card">
    <summary>Nasıl karar vereceğim?</summary>
    <p>Kendinize şunu sorun: <b>Fiyatı, enerji tüketimi, uzun vadeli maliyeti ve kullanıcı deneyimleri birlikte
    düşünüldüğünde, bu ürünü benzer ürünler arasında bilinçli bir tercih olarak önerir miydim?</b></p>
    <ul>
      <li><b>Önerilir:</b> evet, önerirdim.</li>
      <li><b>Nötr:</b> ne öneririm ne vazgeçiririm; iyi ve kötü yanları dengede.</li>
      <li><b>Önerilmez:</b> hayır, benzer ürünler arasında başka bir ürüne bakılmasını söylerdim.</li>
      <li>Yalnızca aynı kategorideki ürünlerle karşılaştırın. "Bilinmiyor" iyi ya da kötü demek değildir.</li>
      <li>"Ortanca", ürünler sıralandığında tam ortada kalan değerdir.</li>
      <li>GreenChoice sitesine bakmayın. Diğer kişiyle bitene kadar konuşmayın.</li>
      <li>Belli bir sayıda Önerilir ya da Önerilmez çıkması gerekmez.</li>
    </ul>
    <p>Kısayollar: 1 Önerilmez, 2 Nötr, 3 Önerilir, Enter kaydet ve sonraki.</p>
  </details>
  <section class="card">
    <div class="meta"><span id="pos"></span><span id="state"></span></div>
    <h2 id="name">Yükleniyor…</h2>
    <a id="link" target="_blank" rel="noopener noreferrer"></a>
    <table><thead><tr><th>Bilgi</th><th>Bu ürün</th><th>Aynı kategorideki ürünler</th></tr></thead><tbody id="facts"></tbody></table>
  </section>
  <section class="card">
    <h3 id="rtitle">Yorumlar</h3>
    <div class="stars" id="stars"></div>
    <div id="reviews"></div>
    <button id="more" hidden></button>
  </section>
</main>
<footer>
  <div class="row" id="labels">
    <button data-v="not_recommended">Önerilmez</button><button data-v="neutral">Nötr</button><button data-v="recommended">Önerilir</button>
    <input id="note" maxlength="200" placeholder="Not (isteğe bağlı)" aria-label="Not">
  </div>
  <div class="row">
    <button id="prev">← Önceki</button><button id="save" class="primary">Kaydet ve sonraki →</button>
    <button id="todo">İlk bitmemiş ürün</button>
    <label>Sıra no: <input id="jump" type="number" min="1"></label><span id="msg" role="status"></span>
  </div>
</footer>
<script>
const $ = id => document.getElementById(id);
let data = null, i = 0, label = "", all = false, busy = false;
function show(text, kind) { $("msg").textContent = text; $("msg").className = kind || ""; }
function firstTodo() { return data.rows.findIndex(r => !r.checked); }
function choose(v) { label = v; $("labels").querySelectorAll("button").forEach(b => {
  b.classList.toggle("on", b.dataset.v === v); b.setAttribute("aria-pressed", b.dataset.v === v); }); }
function cell(tr, text, cls) { const td = tr.insertCell(); td.textContent = text; td.className = cls || ""; }
function reviews(row) {
  const box = $("reviews"), list = all ? row.reviews : row.reviews.slice(0, data.first_reviews);
  box.replaceChildren(...list.map(r => { const d = document.createElement("div"), b = document.createElement("b");
    d.className = "review"; b.textContent = r.stars === null ? "" : r.stars + " yıldız"; d.append(b, r.text); return d; }));
  $("more").hidden = all || row.reviews.length <= data.first_reviews;
  $("rtitle").textContent = $("more").hidden ? "Yorumlar (" + row.reviews.length + ")"
    : "Yorumlar: " + row.reviews.length + " yorumdan rastgele " + list.length + " tanesi";
  $("more").textContent = "Bütün yorumları göster (" + row.reviews.length + ")";
}
function render() {
  const row = data.rows[i], done = data.rows.filter(r => r.checked).length, n = data.rows.length;
  $("count").textContent = done + " / " + n + " bitti"; $("bar").style.width = 100 * done / n + "%";
  $("pos").textContent = row.category + " · Ürün " + (i + 1) + " / " + n;
  $("state").textContent = row.checked ? "✓ Kaydedildi" : "Henüz etiketlenmedi";
  $("name").textContent = row.name;
  $("link").href = /^https:\/\//.test(row.url) ? row.url : "#"; $("link").textContent = "Ürünü " + row.shop + " sitesinde aç";
  $("facts").replaceChildren();
  for (const f of row.facts) { const tr = $("facts").insertRow(); cell(tr, f.name);
    cell(tr, f.value === null ? "Bilinmiyor" : f.value, f.value === null ? "v unknown" : "v"); cell(tr, f.compare, "c"); }
  $("stars").replaceChildren(...row.stars.map((c, k) => { const s = document.createElement("span"); s.textContent = (5 - k) + " yıldız: " + c; return s; }));
  all = false; reviews(row); choose(row.label); $("note").value = row.note; $("jump").value = i + 1; window.scrollTo(0, 0);
}
function go(k) { if (k >= 0 && k < data.rows.length) { i = k; show(""); render(); } }
async function save() {
  if (busy) return;
  if (!label) { show("Önce Önerilir, Nötr veya Önerilmez seçin.", "err"); return; }
  busy = true; const row = data.rows[i], note = $("note").value, chosen = label;
  try {
    const res = await fetch("/api/save", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({id: row.id, cells: {label: chosen}, note: note})});
    const out = await res.json();
    if (!res.ok) { show(out.error || "Kaydedilemedi", "err"); return; }
    row.label = chosen; row.note = note; row.checked = true;
    if (i + 1 < data.rows.length) go(i + 1); else render();
    show(firstTodo() < 0 ? "Hepsi bitti. Teşekkürler!" : "Kaydedildi.", "ok");
  } catch (e) { show("Kaydedilemedi. Komut penceresi kapandıysa komutu yeniden çalıştırın.", "err"); }
  finally { busy = false; }
}
$("labels").querySelectorAll("button").forEach(b => b.onclick = () => choose(b.dataset.v));
$("save").onclick = save; $("prev").onclick = () => go(i - 1);
$("todo").onclick = () => { const k = firstTodo(); k < 0 ? show("Bitmemiş ürün kalmadı.", "ok") : go(k); };
$("jump").onchange = e => go(Number(e.target.value) - 1);
$("more").onclick = () => { all = true; reviews(data.rows[i]); };
document.addEventListener("keydown", e => {
  if (!data || e.repeat) return;
  const tag = e.target.tagName;
  if (e.key === "Enter" && (tag === "BODY" || e.target.id === "note" || e.target.closest("#labels"))) { e.preventDefault(); save(); }
  else if (tag !== "INPUT" && "123".includes(e.key)) choose(["not_recommended", "neutral", "recommended"][Number(e.key) - 1]);
});
fetch("/api/sheet").then(r => r.json()).then(d => { data = d; $("title").textContent = "Ürün etiketleme: " + d.sheet;
  i = Math.max(0, firstTodo()); render(); }).catch(() => show("Tablo okunamadı.", "err"));
</script>
</body>
</html>
"""
