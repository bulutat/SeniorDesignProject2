"""A local page for filling one annotation sheet by clicking (docs/annotation-guideline.md).

`greenchoice label-tool --sheet data/interim/etiketleme_v2/etiketleme_A.csv` serves the page on
127.0.0.1 only. Every saved review is written straight back to the same CSV, in the same columns
and encoding as before, so `collect-labels` and Excel read it unchanged. The sheet is copied next
to itself once when the tool starts. Cells are checked with the same rules as `collect-labels`.

The page shows the review text only: no rating, product, split or reason (annotation guideline).
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd

from greenchoice.config import aspects_config
from greenchoice.nlp.labels import NEG_ONLY, _parse_cell, aspect_names

DONE = "x"


def backup(path: Path) -> Path:
    """Copies the sheet under the first unused `<name>.yedek<N>.csv`, so no copy is replaced."""
    number = 1
    while (copy := path.with_name(f"{path.stem}.yedek{number}.csv")).exists():
        number += 1
    shutil.copy2(path, copy)
    return copy


class SheetFile:
    """One person's sheet in memory; each save rewrites the CSV file in one step.

    Subclasses name the id column (`key`) and the columns they need, set `page`, and add
    `payload()` and `save(item, cells, note)`; product_labels.py uses it for the product sheets.
    """

    key: str
    needed: tuple[str, ...]
    page: str

    def __init__(self, path: Path):
        if not path.exists():
            raise ValueError(f"{path} bulunamadı")
        self.path = path
        self.table = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        missing = [c for c in self.needed if c not in self.table.columns]
        if missing:
            raise ValueError(f"{path.name}: eksik kolonlar {missing}")
        if self.table[self.key].duplicated().any():
            raise ValueError(f"{path.name}: aynı {self.key} birden fazla satırda")
        self.lock = threading.Lock()

    def done(self) -> int:
        return int((self.table["checked"].str.strip() != "").sum())

    def status(self) -> str:
        return f"{self.done()}/{len(self.table)} bitti"

    def store(self, item: str, values: dict[str, str], note: str) -> int:
        """Writes one finished row and returns how many rows are finished."""
        where = self.table.index[self.table[self.key] == item]
        if len(where) != 1:
            raise ValueError(f"{item} bu tabloda yok")
        new = {**values, "note": " ".join(str(note or "").split()), "checked": DONE}
        with self.lock:
            old = {column: self.table.at[where[0], column] for column in new}
            for column, value in new.items():
                self.table.at[where[0], column] = value
            try:
                self._write()
            except ValueError:  # not on disk, so not finished
                for column, value in old.items():
                    self.table.at[where[0], column] = value
                raise
            return self.done()

    def _write(self) -> None:
        draft = self.path.with_name(self.path.stem + ".kaydediliyor.csv")
        self.table.to_csv(draft, index=False, encoding="utf-8-sig")  # what Excel expects
        try:
            os.replace(draft, self.path)
        except PermissionError as exc:
            draft.unlink(missing_ok=True)
            raise ValueError("Tablo kaydedilemedi. Dosya Excel'de açıksa kapatıp yeniden deneyin.") from exc


class LabelSheet(SheetFile):
    """A review sheet: one column per aspect."""

    key = "review_id"
    needed = ("review_id", "text", "checked", "note")

    def __init__(self, path: Path):
        super().__init__(path)
        self.page = PAGE
        self.aspects = aspect_names()
        absent = [a for a in self.aspects if a not in self.table.columns]
        if absent:
            raise ValueError(f"{path.name}: {absent} kolonları yok. Bu tablo eski kılavuzla üretilmiş; "
                             "`greenchoice annotation-pool` ile üretilen yeni tabloyu açın")

    def payload(self) -> dict:
        cfg = aspects_config()
        names = {**cfg["aspects"], **(cfg.get("label_only") or {})}
        rows = [{"review_id": r["review_id"], "text": r["text"], "note": r["note"],
                 "checked": bool(r["checked"].strip()),
                 "cells": {a: r[a] for a in self.aspects}}
                for r in self.table.to_dict("records")]
        return {"sheet": self.path.name, "rows": rows,
                "aspects": [{"id": a, "name": names[a]["name"], "neg_only": a in NEG_ONLY}
                            for a in self.aspects]}

    def save(self, review_id: str, cells: dict, note: str) -> int:
        unknown = sorted(set(cells) - set(self.aspects))
        if unknown:
            raise ValueError(f"bilinmeyen etiket: {unknown}")
        values = {a: ",".join(_parse_cell(cells.get(a, ""), a, review_id)) for a in self.aspects}
        return self.store(review_id, values, note)


def handler_for(sheet: SheetFile, port: int) -> type[BaseHTTPRequestHandler]:
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:  # keep review text out of the console
            pass

        def _send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data: dict) -> None:
            self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json")

        def _allowed(self) -> bool:
            if self.headers.get("Host") in hosts:
                return True
            self._json(HTTPStatus.FORBIDDEN, {"error": "yalnızca bu bilgisayardan açılır"})
            return False

        def do_GET(self) -> None:
            if not self._allowed():
                return
            if self.path == "/":
                self._send(HTTPStatus.OK, sheet.page.encode(), "text/html; charset=utf-8")
            elif self.path == "/api/sheet":
                self._json(HTTPStatus.OK, sheet.payload())
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "bulunamadı"})

        def do_POST(self) -> None:
            if not self._allowed():
                return
            if self.path != "/api/save" or not self.headers.get("Content-Type", "").startswith(
                    "application/json"):
                self._json(HTTPStatus.NOT_FOUND, {"error": "bulunamadı"})
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                done = sheet.save(str(body["id"] if "id" in body else body["review_id"]), dict(body.get("cells") or {}),
                                  str(body.get("note") or ""))
            except (ValueError, KeyError, TypeError) as exc:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._json(HTTPStatus.OK, {"done": done})

    return Handler


def serve(sheet: SheetFile, port: int = 8765, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), handler_for(sheet, port))
    copy = backup(sheet.path)
    url = f"http://127.0.0.1:{port}/"
    print(f"Sayfa: {url}\nTablo: {sheet.path} ({sheet.status()})\n"
          f"Yedek: {copy}\nBitirince bu pencerede Ctrl+C.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


PAGE = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GreenChoice etiketleme</title>
<style>
  :root { --ink:#1d2b24; --muted:#5d6b64; --line:#d7dfda; --bg:#f4f7f5; --green:#2f7d55;
          --red:#b4443a; --blue:#2f5f9e; --card:#fff; }
  * { box-sizing:border-box; }
  body { margin:0; font:16px/1.5 system-ui, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg); }
  header { position:sticky; top:0; z-index:2; background:var(--card); border-bottom:1px solid var(--line);
           padding:10px 20px; display:flex; gap:16px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:17px; margin:0; }
  .bar { flex:1; min-width:160px; height:8px; background:var(--line); border-radius:4px; overflow:hidden; }
  .bar > div { height:100%; background:var(--green); width:0; transition:width .2s; }
  main { max-width:860px; margin:20px auto; padding:0 16px 80px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px 20px; margin-bottom:14px; }
  .meta { color:var(--muted); font-size:14px; display:flex; justify-content:space-between; margin-bottom:8px; }
  .text { font-size:19px; white-space:pre-wrap; }
  .done-tag { color:var(--green); font-weight:600; }
  table { width:100%; border-collapse:collapse; }
  td { padding:7px 4px; border-top:1px solid var(--line); vertical-align:middle; }
  td.name { width:150px; font-weight:600; }
  .opts { display:flex; gap:6px; flex-wrap:wrap; }
  .opts button { border:1px solid var(--line); background:#fff; border-radius:6px; padding:6px 12px;
                 font:inherit; font-size:15px; cursor:pointer; }
  .opts button.on[data-v=""] { background:#e9eeeb; border-color:#9fb0a7; }
  .opts button.on[data-v="pos"] { background:var(--green); border-color:var(--green); color:#fff; }
  .opts button.on[data-v="neg"] { background:var(--red); border-color:var(--red); color:#fff; }
  .opts button.on[data-v="pos,neg"] { background:var(--blue); border-color:var(--blue); color:#fff; }
  .note { display:flex; gap:8px; align-items:center; margin-top:12px; flex-wrap:wrap; }
  .note input { flex:1; min-width:200px; padding:7px 10px; border:1px solid var(--line); border-radius:6px; font:inherit; }
  .chip { border:1px dashed #9fb0a7; background:none; border-radius:14px; padding:3px 10px; font:inherit; font-size:14px; cursor:pointer; }
  .actions { display:flex; gap:10px; flex-wrap:wrap; align-items:center; }
  .actions button { font:inherit; padding:9px 16px; border-radius:7px; border:1px solid var(--line); background:#fff; cursor:pointer; }
  .actions .primary { background:var(--green); border-color:var(--green); color:#fff; font-weight:600; }
  .actions input { width:70px; padding:8px; border:1px solid var(--line); border-radius:6px; font:inherit; }
  #msg { min-height:24px; margin-top:10px; font-weight:600; }
  #msg.err { color:var(--red); } #msg.ok { color:var(--green); }
  details { font-size:15px; } details summary { cursor:pointer; font-weight:600; }
  details li { margin:3px 0; }
  kbd { border:1px solid var(--line); border-radius:4px; padding:0 5px; font-size:13px; background:#fff; }
</style>
</head>
<body>
<header>
  <h1 id="title">Etiketleme</h1>
  <div class="bar"><div id="bar"></div></div>
  <span id="count"></span>
</header>
<main>
  <div class="card">
    <div class="meta"><span id="pos"></span><span id="state"></span></div>
    <div class="text" id="text">Yükleniyor…</div>
  </div>
  <div class="card">
    <table id="aspects"></table>
    <div class="note">
      <label for="note">Not:</label>
      <input id="note" maxlength="200" placeholder="isteğe bağlı">
      <button class="chip" data-chip="kısa süre">kısa süre</button>
      <button class="chip" data-chip="emin değilim">emin değilim</button>
    </div>
  </div>
  <div class="actions">
    <button id="prev">← Önceki</button>
    <button id="save" class="primary">Kaydet ve sonraki →</button>
    <button id="next">Kaydetmeden sonraki</button>
    <button id="todo">İlk bitmemiş yorum</button>
    <span>Sıra no: <input id="jump" type="number" min="1"></span>
  </div>
  <div id="msg"></div>
  <div class="card" style="margin-top:14px">
    <details>
      <summary>Kılavuz özeti (tamamı: docs/annotation-guideline.md)</summary>
      <ul>
        <li>Yalnızca metne bakın. Yorumcu açıkça söylemiyorsa işaretlemeyin; "güzel ürün" hiçbir etiket değildir.</li>
        <li>Yalnızca bu ürün: eski makine, başka marka, satıcı ve kargo etiketlenmez.</li>
        <li><b>Dayanıklılık:</b> olumlu için en az 6 ay sorunsuz kullanım gerekir. Daha kısaysa boş bırakıp nota "kısa süre" yazın. Kırılan parça olumsuzdur.</li>
        <li><b>Enerji:</b> elektrik/su tüketimi ve fatura. "Elektrik kablosu kısa" enerji değildir.</li>
        <li><b>Servis:</b> yetkili servis, kurulum, tamir, garanti. Yalnızca "servis kurdu" yetmez, değerlendirme gerekir.</li>
        <li><b>Arıza:</b> çalışmayı etkileyen belirli kusur ("hata kodu", "hiç soğutmuyor"). Yalnızca olumsuz olur. Göçük, çizik gibi nakliye hasarı arıza değildir.</li>
        <li><b>Gürültü:</b> çalışma sesi ve titreşim.</li>
        <li><b>Performans:</b> ürün çalışırken asıl işini ne kadar iyi yaptığı: yıkama, leke çıkarma, sıkma, kurutma, soğutma, dondurma. "Temiz yıkamıyor", "soğutması zayıf" olumsuz; "hiç soğutmuyor" arızadır.</li>
        <li>Aynı konuda hem iyi hem kötü söz varsa "İkisi de". Son durum esas alınır: "ilk yıl iyiydi, sonra bozuldu" dayanıklılık olumsuz + arıza.</li>
        <li>Kısayollar: <kbd>Enter</kbd> kaydet ve sonraki, <kbd>←</kbd> <kbd>→</kbd> önceki/sonraki (not kutusu dışında).</li>
      </ul>
    </details>
  </div>
</main>
<script>
const LABELS = {"": "Yok", "pos": "Olumlu", "neg": "Olumsuz", "pos,neg": "İkisi de"};
let data = null, i = 0, draft = {};

function show(text, kind) { const m = document.getElementById("msg"); m.textContent = text; m.className = kind || ""; }
function doneCount() { return data.rows.filter(r => r.checked).length; }
function progress() {
  const d = doneCount(), n = data.rows.length;
  document.getElementById("count").textContent = d + " / " + n + " bitti";
  document.getElementById("bar").style.width = (100 * d / n) + "%";
}
function render() {
  const row = data.rows[i];
  draft = Object.assign({}, row.cells);
  document.getElementById("pos").textContent = "Yorum " + (i + 1) + " / " + data.rows.length;
  document.getElementById("state").innerHTML = row.checked ? '<span class="done-tag">✓ Kaydedildi</span>' : "Henüz etiketlenmedi";
  document.getElementById("text").textContent = row.text;
  document.getElementById("note").value = row.note || "";
  document.getElementById("jump").value = i + 1;
  const table = document.getElementById("aspects");
  table.innerHTML = "";
  for (const a of data.aspects) {
    const tr = table.insertRow();
    tr.insertCell().outerHTML = '<td class="name">' + a.name + '</td>';
    const td = tr.insertCell(), box = document.createElement("div");
    box.className = "opts";
    const values = a.neg_only ? ["", "neg"] : ["", "pos", "neg", "pos,neg"];
    for (const v of values) {
      const b = document.createElement("button");
      b.textContent = LABELS[v]; b.dataset.v = v;
      if ((draft[a.id] || "") === v) b.classList.add("on");
      b.onclick = () => { draft[a.id] = v; box.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); };
      box.appendChild(b);
    }
    td.appendChild(box);
  }
  progress();
  window.scrollTo(0, 0);
}
function go(k) { if (k >= 0 && k < data.rows.length) { i = k; show(""); render(); } }
function firstTodo() { const k = data.rows.findIndex(r => !r.checked); return k < 0 ? null : k; }
async function save() {
  const row = data.rows[i], note = document.getElementById("note").value;
  const btn = document.getElementById("save"); btn.disabled = true;
  try {
    const res = await fetch("/api/save", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({review_id: row.review_id, cells: draft, note: note})});
    const out = await res.json();
    if (!res.ok) { show(out.error || "Kaydedilemedi", "err"); return; }
    row.cells = Object.assign({}, draft); row.note = note; row.checked = true;
    if (i + 1 < data.rows.length) { go(i + 1); show("Kaydedildi.", "ok"); }
    else { render(); const k = firstTodo(); show(k === null ? "Hepsi bitti. Teşekkürler!" : "Kaydedildi. Bitmemiş yorumlar var: " + (k + 1) + ". sıradan devam edin.", "ok"); }
  } catch (e) {
    show("Sunucuya ulaşılamadı. Komut penceresi kapandıysa komutu yeniden çalıştırın.", "err");
  } finally { btn.disabled = false; }
}
document.getElementById("save").onclick = save;
document.getElementById("prev").onclick = () => go(i - 1);
document.getElementById("next").onclick = () => go(i + 1);
document.getElementById("todo").onclick = () => { const k = firstTodo(); k === null ? show("Bitmemiş yorum kalmadı.", "ok") : go(k); };
document.getElementById("jump").onchange = e => go(Number(e.target.value) - 1);
document.querySelectorAll(".chip").forEach(c => c.onclick = () => {
  const n = document.getElementById("note"); const t = c.dataset.chip;
  if (!n.value.includes(t)) n.value = n.value ? n.value + "; " + t : t;
});
document.addEventListener("keydown", e => {
  const typing = e.target.tagName === "INPUT";
  if (e.key === "Enter" && e.target.id !== "jump") { e.preventDefault(); save(); }
  else if (!typing && e.key === "ArrowLeft") go(i - 1);
  else if (!typing && e.key === "ArrowRight") go(i + 1);
});
fetch("/api/sheet").then(r => r.json()).then(d => {
  data = d;
  document.getElementById("title").textContent = "Etiketleme: " + d.sheet;
  const k = firstTodo(); i = k === null ? 0 : k; render();
}).catch(() => show("Tablo okunamadı.", "err"));
</script>
</body>
</html>
"""
