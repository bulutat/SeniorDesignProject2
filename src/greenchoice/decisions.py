"""A local page on which the two annotators settle what they labelled differently.

`greenchoice decide --sheet data/interim/etiketleme_v2/uzlasma.csv` (reviews) or
`.../urun_etiketleme_v2/urun_uzlasma.csv` (products). Each choice is written to the `decision` column
of the same file, which `collect-labels` and `collect-product-labels` then read.

The page shows both labels, both notes and what was shown when labelling. Like the labelling pages it
never shows the system's score, label or review analysis, and it suggests no answer.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pandas as pd

from greenchoice.config import aspects_config
from greenchoice.nlp.label_tool import SheetFile
from greenchoice.nlp.labels import NEG_ONLY, NONE
from greenchoice.product_labels import FACTS, TURKISH

ANNOTATORS = ("A", "B")
REVIEW_OPTIONS = {NONE: "Yok", "pos": "Olumlu", "neg": "Olumsuz", "neg,pos": "İkisi de"}
PRODUCT_OPTIONS = {"önerilmez": "Önerilmez", "nötr": "Nötr", "önerilir": "Önerilir"}
RULES = {  # short form of docs/annotation-guideline.md
    "durability": "Olumlu için en az 6 ay sorunsuz kullanım gerekir. Kırılan parça olumsuzdur.",
    "energy": "Elektrik veya su tüketimi ve fatura.",
    "service": "Yetkili servis, kurulum, tamir, garanti. Yalnızca \"servis kurdu\" yetmez, değerlendirme gerekir. "
               "Satıcı ve kargo etiketlenmez.",
    "failure": "Çalışmayı etkileyen belirli kusur. Göçük ve çizik gibi nakliye hasarı arıza değildir.",
    "noise": "Çalışma sesi ve titreşim.",
    "performance": "Asıl işini ne kadar iyi yaptığı: yıkama, sıkma, kurutma, soğutma, dondurma.",
}
PRODUCT_RULE = ("Fiyatı, enerji tüketimi, uzun vadeli maliyeti ve kullanıcı deneyimleri birlikte düşünüldüğünde, bu ürünü "
                "benzer ürünler arasında bilinçli bir tercih olarak önerir miydik?")


def _table(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)


def _options(product: bool, aspect: str = "") -> dict[str, str]:
    if product:
        return PRODUCT_OPTIONS
    return {k: v for k, v in REVIEW_OPTIONS.items() if aspect not in NEG_ONLY or "pos" not in k}


class DecisionSheet(SheetFile):
    """The disagreement file of the reviews or of the products."""

    def __init__(self, path: Path):
        if not path.exists():
            raise ValueError(f"{path} bulunamadı; önce etiketleri birleştirin (collect-labels, collect-product-labels)")
        self.path, self.page, self.lock = path, PAGE, threading.Lock()
        self.table = _table(path)
        self.product = "name" in self.table.columns
        needed = ["product_id" if self.product else "review_id", *ANNOTATORS, "decision",
                  *([] if self.product else ["aspect", "text"])]
        missing = [c for c in needed if c not in self.table.columns]
        if missing:
            raise ValueError(f"{path.name}: eksik kolonlar {missing}")
        self.ids = (self.table["product_id"] if self.product
                    else self.table["review_id"] + "|" + self.table["aspect"]).tolist()
        if len(set(self.ids)) != len(self.ids):
            raise ValueError(f"{path.name}: aynı satır birden fazla")
        self.facts = json.loads(path.with_name(FACTS).read_text(encoding="utf-8")) if self.product else {}
        self.notes = {n: self._notes(n) for n in ANNOTATORS}

    def _notes(self, annotator: str) -> dict[str, str]:
        name = f"{'urun_etiket' if self.product else 'etiketleme'}_{annotator}.csv"
        if not (sheet := self.path.with_name(name)).exists():
            return {}
        rows = _table(sheet)
        return dict(zip(rows["product_id" if self.product else "review_id"], rows["note"], strict=True))

    def done(self) -> int:
        return int((self.table["decision"].str.strip() != "").sum())

    def payload(self) -> dict:
        aspects = {**aspects_config()["aspects"], **(aspects_config().get("label_only") or {})}
        rows = []
        for key, r in zip(self.ids, self.table.to_dict("records"), strict=True):
            aspect = r.get("aspect", "")
            options = _options(self.product, aspect)
            shown = {n: ",".join(sorted(r[n].split(","))) if r[n] else NONE for n in ANNOTATORS}
            item = key if self.product else r["review_id"]
            rows.append({"id": key, "options": options, "decision": _match(r["decision"], options),
                         "labels": {n: options.get(shown[n], shown[n]) for n in ANNOTATORS},
                         "notes": {n: self.notes[n].get(item, "") for n in ANNOTATORS},
                         "rule": PRODUCT_RULE if self.product else RULES[aspect],
                         "title": r["name"] if self.product else aspects[aspect]["name"],
                         "text": r.get("text", ""), "product": self.facts.get(key)})
        return {"sheet": self.path.name, "rows": rows}

    def save(self, item: str, cells: dict, note: str = "") -> int:
        if item not in self.ids:
            raise ValueError(f"{item} bu tabloda yok")
        row = self.ids.index(item)
        decision = str(cells.get("decision") or "")
        if decision not in _options(self.product, "" if self.product else self.table.at[row, "aspect"]):
            raise ValueError("Önce bir karar seçin.")
        with self.lock:
            old, self.table.at[row, "decision"] = self.table.at[row, "decision"], decision
            try:
                self._write()
            except ValueError:  # not on disk, so not decided
                self.table.at[row, "decision"] = old
                raise
            return self.done()


def _match(decision: str, options: dict[str, str]) -> str:
    """A decision typed in Excel ("pos, neg", "Nötr") as one of the options, else empty."""
    english = {v: k for k, v in TURKISH.items()}
    text = decision.strip()
    text = english.get(text, text)
    parts = ",".join(sorted(p.strip().lower() for p in text.split(",") if p.strip()))
    return parts if parts in options else ""


PAGE = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GreenChoice ortak karar</title>
<style>
  :root { --ink:#1d2b24; --muted:#5d6b64; --line:#d7dfda; --bg:#f4f7f5; --green:#2f7d55; --red:#b4443a; }
  * { box-sizing:border-box; }
  body { margin:0; font:16px/1.5 system-ui, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg); padding-bottom:130px; }
  header { position:sticky; top:0; z-index:2; background:#fff; border-bottom:1px solid var(--line); padding:10px 20px; display:flex; gap:16px; align-items:center; }
  header h1 { font-size:17px; margin:0; }
  .bar { flex:1; height:8px; background:var(--line); border-radius:4px; overflow:hidden; } .bar > div { height:100%; background:var(--green); width:0; }
  main { max-width:900px; margin:18px auto; padding:0 16px; }
  .card { background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px 20px; margin-bottom:14px; }
  .meta { color:var(--muted); font-size:14px; } h2 { font-size:20px; margin:4px 0 8px; line-height:1.35; }
  #text { font-size:19px; white-space:pre-wrap; overflow-wrap:anywhere; margin:0; }
  .two { display:grid; grid-template-columns:1fr 1fr; gap:14px; } .two > div { border:1px solid var(--line); border-radius:8px; padding:10px 14px; }
  .two strong { display:block; font-size:18px; } .two small { color:var(--muted); font-size:14px; }
  #rule { margin:12px 0 0; color:var(--muted); font-size:15px; }
  table { width:100%; border-collapse:collapse; } th, td { text-align:left; padding:6px 8px 6px 0; border-top:1px solid var(--line); vertical-align:top; }
  th { font-size:14px; color:var(--muted); font-weight:500; } td.v { font-weight:600; } td.c { color:var(--muted); font-size:14px; }
  .review { border-top:1px solid var(--line); padding:8px 0; white-space:pre-wrap; overflow-wrap:anywhere; } .review b { margin-right:8px; }
  button { font:inherit; padding:8px 14px; border-radius:7px; border:1px solid #9fb0a7; background:#fff; cursor:pointer; }
  button:focus-visible { outline:3px solid #7fb2d6; outline-offset:1px; }
  footer { position:fixed; bottom:0; left:0; right:0; background:#fff; border-top:1px solid var(--line); padding:10px 16px; }
  .row { max-width:900px; margin:0 auto 8px; display:flex; gap:8px; align-items:center; flex-wrap:wrap; } .row:last-child { margin-bottom:0; }
  #options button { min-width:120px; font-weight:600; } #options .on { background:var(--ink); border-color:var(--ink); color:#fff; }
  .primary { background:var(--green); border-color:var(--green); color:#fff; font-weight:600; }
  #msg { font-weight:600; } #msg.err { color:var(--red); } #msg.ok { color:var(--green); }
</style>
</head>
<body>
<header><h1 id="title">Ortak karar</h1><div class="bar"><div id="bar"></div></div><span id="count"></span></header>
<main>
  <section class="card">
    <div class="meta" id="pos"></div>
    <h2 id="name">Yükleniyor…</h2>
    <p id="text"></p>
  </section>
  <section class="card">
    <div class="two"><div><small>A (Atahan)</small><strong id="A"></strong><small id="noteA"></small></div>
      <div><small>B (Ali)</small><strong id="B"></strong><small id="noteB"></small></div></div>
    <p id="rule"></p>
  </section>
  <section class="card" id="product" hidden>
    <table><thead><tr><th>Bilgi</th><th>Bu ürün</th><th>Aynı kategorideki ürünler</th></tr></thead><tbody id="facts"></tbody></table>
    <h3 id="rtitle"></h3><div id="reviews"></div>
  </section>
</main>
<footer>
  <div class="row" id="options"></div>
  <div class="row"><button id="prev">← Önceki</button><button id="save" class="primary">Kaydet ve sonraki →</button>
    <button id="todo">İlk kararsız</button><span id="msg" role="status"></span></div>
</footer>
<script>
const $ = id => document.getElementById(id);
let data = null, i = 0, choice = "", busy = false;
function show(text, kind) { $("msg").textContent = text; $("msg").className = kind || ""; }
function firstTodo() { return data.rows.findIndex(r => !r.decision); }
function choose(v) { choice = v; for (const b of $("options").children) { b.classList.toggle("on", b.dataset.v === v); b.setAttribute("aria-pressed", b.dataset.v === v); } }
function cell(tr, text, cls) { const td = tr.insertCell(); td.textContent = text; td.className = cls; }
function render() {
  const row = data.rows[i], n = data.rows.length, done = data.rows.filter(r => r.decision).length;
  $("count").textContent = done + " / " + n + " karar"; $("bar").style.width = 100 * done / n + "%";
  $("pos").textContent = (i + 1) + " / " + n + (row.decision ? " · ✓ Karar verildi" : " · Karar bekliyor");
  $("name").textContent = row.title; $("text").textContent = row.text; $("rule").textContent = row.rule;
  for (const who of ["A", "B"]) { $(who).textContent = row.labels[who]; $("note" + who).textContent = row.notes[who] ? "Not: " + row.notes[who] : ""; }
  $("options").replaceChildren(...Object.entries(row.options).map(([v, text]) => { const b = document.createElement("button");
    b.dataset.v = v; b.textContent = text; b.onclick = () => choose(v); return b; }));
  const p = row.product; $("product").hidden = !p;
  if (p) {
    $("facts").replaceChildren();
    for (const f of p.facts) { const tr = $("facts").insertRow(); cell(tr, f.name, ""); cell(tr, f.value === null ? "Bilinmiyor" : f.value, "v"); cell(tr, f.compare, "c"); }
    $("rtitle").textContent = "Yorumlar (" + p.reviews.length + ")";
    $("reviews").replaceChildren(...p.reviews.map(r => { const d = document.createElement("div"), b = document.createElement("b");
      d.className = "review"; b.textContent = r.stars === null ? "" : r.stars + " yıldız"; d.append(b, r.text); return d; }));
  }
  choose(row.decision); window.scrollTo(0, 0);
}
function go(k) { if (k >= 0 && k < data.rows.length) { i = k; show(""); render(); } }
async function save() {
  if (busy) return;
  if (!choice) { show("Önce bir karar seçin.", "err"); return; }
  busy = true; const row = data.rows[i], chosen = choice;
  try {
    const res = await fetch("/api/save", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({id: row.id, cells: {decision: chosen}})});
    const out = await res.json();
    if (!res.ok) { show(out.error || "Kaydedilemedi", "err"); return; }
    row.decision = chosen;
    if (i + 1 < data.rows.length) go(i + 1); else render();
    show(firstTodo() < 0 ? "Hepsine karar verildi. Teşekkürler!" : "Kaydedildi.", "ok");
  } catch (e) { show("Kaydedilemedi. Komut penceresi kapandıysa komutu yeniden çalıştırın.", "err"); }
  finally { busy = false; }
}
$("save").onclick = save; $("prev").onclick = () => go(i - 1);
$("todo").onclick = () => { const k = firstTodo(); k < 0 ? show("Kararsız satır kalmadı.", "ok") : go(k); };
fetch("/api/sheet").then(r => r.json()).then(d => { data = d; $("title").textContent = "Ortak karar: " + d.sheet;
  if (!d.rows.length) { $("name").textContent = "Farklı etiket yok."; return; } i = Math.max(0, firstTodo()); render(); }).catch(() => show("Tablo okunamadı.", "err"));
</script>
</body>
</html>
"""
