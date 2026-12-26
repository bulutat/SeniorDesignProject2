"""The user study as one Google Form, for people who take part online (docs/kullanici-calismasi.md).

`greenchoice study-form` writes a Google Apps Script file. Run once at script.google.com, it builds the
form in the researcher's own account: a shorter version of `study-tool`, with four of its
eight pairs. The product cards
are pictures, because a form cannot show the score table. The file never holds the right answers.
`greenchoice study-form-import` turns the form's CSV download into sonuclar_F.csv for `study-report`.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import html
import io
import json
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from greenchoice.study import (
    AGES,
    COLUMNS,
    GROUPS,
    ITEMS,
    PREFERENCES,
    STUDY,
    UNKNOWN,
    answer_rows,
    task_order,
)

SCRIPT = "form_kur.gs"
RESULTS = "sonuclar_F.csv"
# Everyone gets the same link. The birth month decides the group; only the group is asked, not the month.
MONTHS = {1: "Ocak, Mayıs veya Eylül", 2: "Şubat, Haziran veya Ekim",
          3: "Mart, Temmuz veya Kasım", 4: "Nisan, Ağustos veya Aralık"}
CONSENT = "18 yaşından büyüğüm, bilgilendirmeyi okudum ve katılmayı kabul ediyorum."
ABOUT = """GreenChoice, beyaz eşyaları enerji, uzun vadeli maliyet, dayanıklılık, servis, fiyat ve kullanıcı yorumlarına göre 100 üzerinden puanlayan bir öğrenci projesidir (MEF Üniversitesi, COMP 492). Bu kısa anket, puanların ne kadar anlaşılır olduğunu ölçer.

4 kez iki ürün göreceksiniz. İkisinin de ihtiyacınıza uygun olduğunu ve birini gerçekten alacağınızı düşünün. Değerlendirilen siz değil, sistemdir. Lütfen tek seferde doldurun ve önceki sayfalara dönmeyin.

Adınız veya iletişim bilginiz sorulmaz, cevaplar Google Forms üzerinde saklanır ve yalnızca toplu olarak raporlanır. Yazılı cevapta kimseyi tanıtan bilgi vermeyin. Katılım gönüllüdür: sayfayı kapatırsanız cevaplarınız bize ulaşmaz. Cevaplar isimsiz olduğu için gönderdikten sonra sizinkiler bulunup silinemez.

Proje ekibi: Atahan Bulut, Ali Rubar Kal. Danışman: Tuna Çakar."""
# The form is short on purpose: one fridge and one washing machine per condition. Both sets have the same
# main reasons (fridge: energy, washing machine: lifetime cost), so they are equally hard.
FORM_PAIRS = ("C1", "C3", "C5", "C7")
FORM_ITEMS = ("K1", "K4", "K5")  # understanding, use, trust
LABELS = {"recommended": "Önerilir", "neutral": "Nötr", "not_recommended": "Önerilmez"}
CSS = """*{box-sizing:border-box} body{margin:0;width:380px;font:16px/1.45 "Segoe UI",system-ui,sans-serif;color:#15211a;background:#fff}
.card{border:1px solid #b9c7be;border-radius:10px;padding:14px 16px;margin:2px 2px 12px} .letter{font-weight:700;color:#0f3d2b}
h2{font-size:17px;line-height:1.3;margin:2px 0 6px} .facts{color:#4c5b52;margin:0 0 8px;font-size:15px}
.score strong{font-size:34px;line-height:1.1} .tag{font-weight:600;margin-left:8px;color:#4c5b52}
.recommended{color:#1f6a40} .not_recommended{color:#a83222} table{width:100%;border-collapse:collapse;margin:10px 0 6px;font-size:15px}
th,td{text-align:left;padding:4px 0;border-top:1px solid #d5dfd8;font-weight:400} td{text-align:right} thead th{color:#4c5b52;font-size:13px}
ul{margin:8px 0 0;padding-left:20px} li{margin:3px 0;font-size:15px}"""


def _number(value: float, digits: int) -> str:
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def short_study(study: dict) -> dict:
    """The part of the frozen study that the form uses."""
    pairs = [p for p in study["pairs"] if p["id"] in FORM_PAIRS]
    if len(pairs) != len(FORM_PAIRS):
        raise ValueError("formdaki çiftler çalışma dosyasında yok")
    return {**study, "pairs": pairs}


def _card(product: dict, letter: str, explained: bool, criteria: dict[str, str]) -> str:
    text = html.escape
    out = [f'<div class="letter">Ürün {letter}</div>', f"<h2>{text(product['name'])}</h2>",
           (f'<p class="facts">{_number(product["price"], 0)} TL · {_number(product["capacity"], 0)} {product["unit"]}'
           f' · Enerji sınıfı {text(product["energy_class"])}</p>'),
           (f'<div class="score"><strong>{_number(product["score"], 1)}</strong> / 100'
           f'<span class="tag {product["label"]}">{LABELS[product["label"]]}</span></div>')]
    if explained:
        rows = "".join(f"<tr><th>{text(criteria[c['id']])}</th><td>{_number(c['points'], 1)} / "
                       f"{_number(c['max'], 0)}</td></tr>" for c in product["criteria"])
        out.append(f'<table><thead><tr><th>Kriter</th><th style="text-align:right">Aldığı puan / en fazla</th></tr>'
                   f"</thead><tbody>{rows}</tbody></table>")
        if product["texts"]:
            out.append("<ul>" + "".join(f"<li>{text(t['text'])}</li>" for t in product["texts"]) + "</ul>")
    return f'<div class="card">{"".join(out)}</div>'


def pictures(study: dict) -> dict[str, str]:
    """Picture name -> HTML: each pair in both conditions."""
    names = study["criteria"]
    out = {}
    for pair in study["pairs"]:
        for condition in "SA":
            out[f"{condition}_{pair['id']}"] = "".join(
                _card(p, letter, condition == "A", names) for p, letter in zip(pair["products"], "XY", strict=True))
    return out


def find_browser() -> str:
    places = [shutil.which(n) for n in ("chrome", "google-chrome", "chromium", "msedge")]
    places += [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    for place in places:
        if place and Path(place).exists():
            return place
    raise ValueError("Kart resimleri için Chrome veya Edge bulunamadı")


def draw(pages: dict[str, str], folder: Path, browser: str) -> dict[str, bytes]:
    """Screenshots at twice the size, cut to the cards; small PNG files, since they go into the script."""
    from PIL import Image, ImageChops

    def one(item: tuple[str, str]) -> tuple[str, bytes]:
        name, body = item
        source, target = Path(work) / f"{name}.html", Path(work) / f"{name}.png"
        source.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>{body}', encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={work}/{name}", "--force-device-scale-factor=2",
                        "--window-size=600,1800", f"--screenshot={target}", source.as_uri()],
                       check=True, capture_output=True, timeout=60)
        image = Image.open(target).convert("RGB")
        box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
        if box is None or box[3] >= image.height - 2:
            raise ValueError(f"{name}: kart resmi boş ya da sığmadı")
        data = io.BytesIO()
        image.crop((0, 0, 760, box[3] + 8)).quantize(40).save(data, "PNG", optimize=True)
        (folder / f"{name}.png").write_bytes(data.getvalue())
        return name, data.getvalue()

    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work, ThreadPoolExecutor(4) as pool:
        return dict(pool.map(one, pages.items()))


def blocks(study: dict) -> list[list[dict]]:
    """The whole form: opening pages, one block of pages per group, closing page."""
    pairs = {p["id"]: p for p in study["pairs"]}
    scale = {"type": "scale", "low": "Kesinlikle katılmıyorum", "high": "Kesinlikle katılıyorum"}
    opening = [{"title": "", "help": "", "items": [
        {"type": "check", "title": "Onam", "options": [CONSENT]},
        {"type": "choice", "title": "Yaş aralığınız", "options": list(AGES)},
        {"type": "choice", "title": "Son 3 yılda beyaz eşya aldınız mı veya alımına katıldınız mı?",
         "options": ["Evet", "Hayır"]},
        {"type": "group", "title": "Doğum ayınız aşağıdakilerden hangisinde?",
         "help": "Yalnızca soruların sırasını belirlemek için soruyoruz.", "options": list(MONTHS.values())}]}]
    out = [opening]
    for group in GROUPS:
        pages = []
        for place, part in enumerate(task_order(study, group), 1):
            for task, pair_id in enumerate(part["pairs"], 1):
                pair = pairs[pair_id]
                high = ["X'in", "Y'nin"][pair["higher"]]
                pages.append({"title": f"Karşılaştırma {2 * (place - 1) + task} / 4", "help": "", "items": [
                    {"type": "image", "picture": f"{part['condition']}_{pair_id}", "title": "Ürün X ve Ürün Y"},
                    {"type": "choice", "title": "Hangi ürünü seçerdiniz?", "options": ["Ürün X", "Ürün Y"]},
                    {"type": "choice", "title": f"Ürün {high} skoru daha yüksek. Bunun ana nedeni sizce nedir?",
                     "options": [_reason(study, o) for o in pair["options"]]}]})
            pages.append({"title": "Son iki karşılaştırma hakkında",
                          "help": "Yalnızca az önce gördüğünüz iki karşılaştırmayı düşünün.",
                          "items": [{**scale, "title": ITEMS[k]} for k in FORM_ITEMS]})
        out.append(pages)
    out.append([{"title": "Son soru", "help": "", "items": [
        {"type": "choice", "title": "Hangi gösterimi tercih edersiniz?", "options": list(PREFERENCES)},
        {"type": "text", "title": "Açıklamalarda anlaşılmayan veya eksik bulduğunuz bir şey oldu mu? (isteğe bağlı)"}]}])
    return out


def numbered(form: list[list[dict]]) -> list[list[dict]]:
    """Page numbers as one person sees them. Google's own bar would count the pages of all four groups."""
    total = len(form[0]) + len(form[1]) + len(form[-1])
    out = [form[0]]
    for number, block in enumerate(form[1:], 1):
        start = total if number == len(form) - 1 else len(form[0]) + 1
        out.append([{**page, "title": f"Sayfa {start + i} / {total}: {page['title']}"} for i, page in enumerate(block)])
    return out


def _reason(study: dict, option: str) -> str:
    return "Bilmiyorum" if option == UNKNOWN else study["criteria"][option]


def script(study: dict, images: dict[str, bytes]) -> str:
    def lines(data: bytes) -> str:
        text = base64.b64encode(data).decode()
        return "\n".join(text[i:i + 160] for i in range(0, len(text), 160))

    coded = ",\n".join(f"{json.dumps(name)}: `{lines(data)}`" for name, data in images.items())
    form = numbered(blocks(study))
    pages = len(form[0]) + len(form[1]) + len(form[-1])
    # without the page numbers: a new title does not need a new form
    version = hashlib.sha256((ABOUT + coded + json.dumps(blocks(study))).encode()).hexdigest()[:12]
    return (BUILDER.replace("__VERSION__", version).replace("__ABOUT__", json.dumps(f"Sayfa 1 / {pages}\n\n{ABOUT}", ensure_ascii=False))
            .replace("__BLOCKS__", json.dumps(form, ensure_ascii=False, indent=1))
            .replace("__IMAGES__", coded))


def write_form(folder: Path, browser: str | None = None) -> dict:
    study = short_study(_study(folder))
    out = folder / "google_form"
    images = draw(pictures(study), out / "resimler", browser or find_browser())
    path = out / SCRIPT
    path.write_text(script(study, images), encoding="utf-8")
    return {"script": str(path), "kilobytes": round(path.stat().st_size / 1024), "pictures": len(images)}


def _study(folder: Path) -> dict:
    source = folder / STUDY
    if not source.exists():
        raise ValueError(f"{source} bulunamadı; önce `greenchoice study-pairs` çalıştırın")
    return json.loads(source.read_text(encoding="utf-8"))


def _questions(pages: list[dict]) -> list[dict]:
    return [q for page in pages for q in page["items"] if q["type"] != "image"]


def read_answers(study: dict, rows: list[list[str]]) -> pd.DataFrame:
    """The form's CSV rows (header first). Columns are checked by order and title, because the groups
    repeat the same questions; an answer outside the person's own group stops the import."""
    form = blocks(study)
    sizes = [len(_questions(b)) for b in form]
    expected = [q["title"] for b in form for q in _questions(b)]
    if [t.strip() for t in rows[0][1:]] != expected:  # the first column is the time stamp, which is not kept
        raise ValueError("CSV sütunları formdaki sorularla aynı değil; formda soru değiştirilmiş olabilir")
    pairs = {p["id"]: p for p in study["pairs"]}
    tables = []
    for number, row in enumerate([r for r in rows[1:] if any(r)], 1):
        who, cells, parts = f"F{number:02d}", iter(row[1:]), []
        for size in sizes:
            parts.append([next(cells).strip() for _ in range(size)])
        consent, age, bought, months = parts[0]
        group = next((g for g, text in MONTHS.items() if text == months), None)
        if group is None or any(any(parts[g]) for g in GROUPS if g != group):
            raise ValueError(f"{who}: cevaplar tek bir gruba ait değil")
        mine, tasks, ratings = iter(parts[group]), {}, {}
        for part in task_order(study, group):
            for pair_id in part["pairs"]:
                pair, choice, reason = pairs[pair_id], next(mine), next(mine)
                tasks[pair_id] = {
                    "choice": {f"Ürün {n}": p["id"] for n, p in zip("XY", pair["products"], strict=True)}.get(choice),
                    "reason": {_reason(study, o): o for o in pair["options"]}.get(reason)}
            ratings[part["condition"]] = {k: _int(next(mine)) for k in FORM_ITEMS}
        preference, open_1 = parts[-1]
        tables.append(answer_rows(study, who, group, {
            "consent": consent == CONSENT, "age": age, "bought": bought, "tasks": tasks,
            "ratings": ratings, "preference": preference, "open_1": open_1}, FORM_ITEMS, short=True))
    if not tables:
        raise ValueError("CSV dosyasında cevap yok")
    return pd.concat(tables, ignore_index=True)[COLUMNS]


def _int(text: str) -> int | None:
    return int(text) if text.isdigit() else None


def import_answers(folder: Path, source: Path) -> dict:
    """The download always holds every answer, so the results file is written anew each time."""
    with source.open(encoding="utf-8-sig", newline="") as handle:
        table = read_answers(short_study(_study(folder)), list(csv.reader(handle)))
    table.to_csv(folder / RESULTS, index=False, encoding="utf-8-sig")
    people = table.drop_duplicates("katilimci")
    return {"participants": len(people), "groups": people["grup"].astype(int).value_counts().sort_index().to_dict(),
            "out": str(folder / RESULTS)}


BUILDER = r"""// GreenChoice kullanıcı çalışması: Google Form kurucu. `greenchoice study-form` üretti, elle değiştirmeyin.
// Üstte "formuKur" seçiliyken Çalıştır'a basın. Süre yetmezse aynı düğmeye yeniden basın, kaldığı yerden devam eder.
const HAKKINDA = __ABOUT__;
const SURUM = "__VERSION__"; // betik değişirse eski forma dokunulmaz, yenisi kurulur
const LIMIT_MS = 4 * 60 * 1000; // Google bir çalıştırmayı 6 dakikada keser

function formuKur() {
  const start = Date.now(), store = PropertiesService.getScriptProperties();
  if (store.getProperty("version") !== SURUM) store.deleteAllProperties();
  let form;
  if (store.getProperty("form")) {
    form = FormApp.openById(store.getProperty("form"));
  } else {
    form = FormApp.create("GreenChoice kullanıcı çalışması");
    store.setProperties({version: SURUM, form: form.getId(), done: "0", count: "0"});
  }
  if (store.getProperty("ready")) { // form kurulu: yalnızca sayfa başlıkları ve çubuk güncellenir
    form.setDescription(HAKKINDA).setProgressBar(false);
    const titles = [].concat(...BOLUMLER_()).map(page => page.title).filter(title => title);
    form.getItems(FormApp.ItemType.PAGE_BREAK).forEach((item, i) => item.asPageBreakItem().setTitle(titles[i]));
    return linkler_(form);
  }
  form.setDescription(HAKKINDA).setCollectEmail(false).setLimitOneResponsePerUser(false)
    .setAllowResponseEdits(false).setShowLinkToRespondAgain(false).setPublishingSummary(false)
    .setProgressBar(false) // it would count the pages of all four groups (26), a person sees 8
    .setConfirmationMessage("Teşekkür ederiz! Cevaplarınız kaydedildi.");
  // yarım kalan bölüm silinip baştan kurulur
  for (let i = form.getItems().length - 1; i >= Number(store.getProperty("count")); i--) form.deleteItem(i);
  const blocks = BOLUMLER_();
  for (let b = Number(store.getProperty("done")); b < blocks.length; b++) {
    if (Date.now() - start > LIMIT_MS) {
      Logger.log("BİTMEDİ: " + b + " / " + blocks.length + " bölüm hazır. Çalıştır düğmesine yeniden basın.");
      return;
    }
    const first = bolumEkle_(form, blocks[b], store);
    const save = {done: String(b + 1), count: String(form.getItems().length)};
    if (first) save["page" + b] = String(first.getId());
    store.setProperties(save);
    Logger.log((b + 1) + " / " + blocks.length + " bölüm hazır");
  }
  const page = b => form.getItemById(Number(store.getProperty("page" + b))).asPageBreakItem();
  const last = blocks.length - 1;
  const question = form.getItemById(Number(store.getProperty("group"))).asMultipleChoiceItem();
  const months = blocks[0][blocks[0].length - 1].items.find(q => q.type === "group").options;
  question.setChoices(months.map((text, i) => question.createChoice(text, page(i + 1))));
  // bir bölümün sonundan sonraki gruba değil, son sorulara gidilir
  for (let b = 2; b < last; b++) page(b).setGoToPage(page(last));
  if (form.supportsAdvancedResponderPermissions && form.supportsAdvancedResponderPermissions()) form.setPublished(true);
  store.setProperty("ready", "1");
  linkler_(form);
}

function linkler_(form) {
  Logger.log("FORM HAZIR");
  Logger.log("Katılımcılara gönderilecek bağlantı: " + form.getPublishedUrl());
  Logger.log("Sizin düzenleme bağlantınız (paylaşmayın): " + form.getEditUrl());
}

function bolumEkle_(form, pages, store) {
  let first = null;
  pages.forEach(page => {
    if (page.title) {
      const item = form.addPageBreakItem().setTitle(page.title);
      if (page.help) item.setHelpText(page.help);
      first = first || item;
    }
    page.items.forEach(q => soruEkle_(form, q, store));
  });
  return first;
}

function soruEkle_(form, q, store) {
  if (q.type === "image") {
    const bytes = Utilities.base64Decode(RESIMLER_()[q.picture].replace(/\s/g, ""));
    form.addImageItem().setTitle(q.title).setImage(Utilities.newBlob(bytes, "image/png", q.picture + ".png")).setWidth(480);
  } else if (q.type === "scale") {
    form.addScaleItem().setTitle(q.title).setBounds(1, 5).setLabels(q.low, q.high).setRequired(true);
  } else if (q.type === "text") {
    form.addParagraphTextItem().setTitle(q.title);
  } else if (q.type === "check") {
    form.addCheckboxItem().setTitle(q.title).setChoiceValues(q.options).setRequired(true);
  } else {
    const item = form.addMultipleChoiceItem().setTitle(q.title).setChoiceValues(q.options).setRequired(true);
    if (q.help) item.setHelpText(q.help);
    if (q.type === "group") store.setProperty("group", String(item.getId()));
  }
}

function BOLUMLER_() { return __BLOCKS__; }

function RESIMLER_() { return {
__IMAGES__
}; }
"""
