"""Uçtan uca offline pipeline: CSV -> temizleme -> NLP -> özellikler -> skor -> SQLite.

Kullanım:
    greenchoice build                      # data/sample ile (sentetik örnek veri)
    greenchoice build --source interim     # data/interim/products.csv + reviews.csv
    greenchoice build --source <klasör> --eprel data/raw/eprel.csv --db <yol>
    greenchoice collect-labels             # etiketleme tabloları -> kappa + altın etiketler
    greenchoice eval-nlp                   # altın etiketlerin test bölümünde P/R/F1
    greenchoice check-pilot --products data/raw/pilot_products.csv --eprel data/raw/eprel_manual.csv
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from greenchoice import db
from greenchoice.collect.eprel_manual import load_manual_eprel
from greenchoice.collect.http import PoliteClient
from greenchoice.collect.pilot import load_pilot_list, pilot_report
from greenchoice.collect.sheets import build_template, export_csvs
from greenchoice.config import INTERIM_DIR, SAMPLE_DIR, categories_config, chat_settings, db_path
from greenchoice.contracts import PRODUCT_COLUMNS, REVIEW_COLUMNS, conform
from greenchoice.nlp.aggregate import product_review_features
from greenchoice.preprocess.capacity import apply_title_capacity
from greenchoice.preprocess.energy_labels import apply_energy_sources, load_energy_labels
from greenchoice.preprocess.matching import merge_eprel
from greenchoice.preprocess.products import clean_products
from greenchoice.preprocess.reviews import clean_reviews
from greenchoice.preprocess.tco import add_tco
from greenchoice.scoring.criteria import compute_criteria
from greenchoice.scoring.service import score_products

SOURCES = {"sample": SAMPLE_DIR, "interim": INTERIM_DIR}


def build(source_dir: Path, out_db: Path, eprel_csv: Path | None = None,
          nlp: str = "rule", nlp_model: Path | None = None,
          energy_labels_csv: Path | None = None) -> dict:
    products = conform(pd.read_csv(source_dir / "products.csv", dtype={"product_id": str}),
                       PRODUCT_COLUMNS)
    reviews = conform(pd.read_csv(source_dir / "reviews.csv",
                                  dtype={"review_id": str, "product_id": str}), REVIEW_COLUMNS)

    products = clean_products(products)
    if eprel_csv:
        products = merge_eprel(products, load_manual_eprel(eprel_csv))
    labels = load_energy_labels(energy_labels_csv) if energy_labels_csv else None
    products = apply_energy_sources(products, labels)
    products = apply_title_capacity(products)
    products = add_tco(products)
    reviews = clean_reviews(reviews)
    reviews = reviews[reviews["product_id"].isin(products["product_id"])]

    from greenchoice.nlp.training import load_extractor

    extractor = load_extractor(nlp, nlp_model)
    review_aspects = extractor.extract_df(reviews, column="text_product")
    review_feats = product_review_features(reviews, review_aspects)

    features = products.merge(review_feats, on="product_id", how="left")
    features["n_reviews"] = features["n_reviews"].fillna(0).astype(int)
    features = pd.concat([features, compute_criteria(features)], axis=1)

    scored = score_products(features)
    scores = pd.DataFrame({
        "product_id": scored["product_id"],
        "category": scored["category"],
        "method": scored["method"],
        "score": scored["score"],
        "label": scored["label"],
        "sub_scores_json": scored["sub_scores"].map(json.dumps),
        "explanations_json": scored["explanations"].map(
            lambda e: json.dumps(e, ensure_ascii=False)),
    })

    db.write_tables({
        "products": products,
        "reviews": reviews,
        "review_aspects": review_aspects,
        "product_features": features,
        "scores": scores,
    }, out_db)

    return {
        "db": str(out_db),
        "products": len(products),
        "eprel_matched": int(products["eprel_matched"].sum()) if "eprel_matched" in products else 0,
        "energy_source": products["energy_source"].fillna("none").value_counts().to_dict(),
        "capacity_known": int(products["capacity"].notna().sum()),
        "reviews": len(reviews),
        "aspect_mentions": len(review_aspects),
        "nlp_method": extractor.method,
        "label_counts": scores["label"].value_counts().to_dict(),
    }


def eval_nlp(gold_csv: Path, reviews_csv: Path = INTERIM_DIR / "reviews.csv",
             split: str = "test", nlp: str = "rule", nlp_model: Path | None = None) -> pd.DataFrame:
    """One extractor (rule, tfidf or berturk) against the gold labels of one split (nlp/labels.py).

    The gold file holds ids and labels only; review text comes from reviews_csv and goes through
    the same cleaning as `build`. An older gold file with a "text" column is still accepted.
    """
    from greenchoice.nlp.evaluate import evaluate_aspects
    from greenchoice.nlp.labels import model_aspects

    gold = pd.read_csv(gold_csv, dtype={"review_id": str})
    if "split" in gold.columns:
        gold = gold[gold["split"] == split]
    if gold.empty:
        raise ValueError(f"{gold_csv}: '{split}' bölümünde etiket yok")
    ids = gold["review_id"].drop_duplicates().tolist()  # every labelled review stays in the test
    if "text" in gold.columns:
        source = gold.drop_duplicates("review_id")[["review_id", "text"]].assign(
            product_id="", rating=None, date=None)
    else:
        source = pd.read_csv(reviews_csv, dtype={"review_id": str, "product_id": str})
    reviews = clean_reviews(conform(source[source["review_id"].isin(ids)], REVIEW_COLUMNS))
    lost = sorted(set(ids) - set(reviews["review_id"]))
    if lost:
        raise ValueError(f"{len(lost)} etiketli yorum metni bulunamadı veya temizlikte düştü: {lost[:5]}")
    from greenchoice.nlp.training import load_extractor
    pred = load_extractor(nlp, nlp_model).extract_df(reviews, column="text_product")
    # aspects that are only labelled (decision 32) have no extractor to measure
    return evaluate_aspects(gold[gold["aspect"].isin(model_aspects())], pred, ids)


def collect_labels(sheets_dir: Path, out_dir: Path, seed: int = 491) -> dict:
    """Filled sheets -> raw labels, kappa table, disagreement file and gold file (nlp/labels.py)."""
    from greenchoice.nlp.labels import agreement, build_gold, read_sheet
    from greenchoice.nlp.pool import ANNOTATORS, LLM_ANNOTATOR

    pool = pd.read_csv(sheets_dir / "pool.csv", dtype=str)
    parts, report, texts = [], {}, {}
    for name in ANNOTATORS:
        path = sheets_dir / f"etiketleme_{name}.csv"
        if not path.exists():
            continue
        sheet = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        mine = set(pool.loc[pool["annotators"].str.split(",").map(lambda a, n=name: n in a),
                            "review_id"])
        extra = sorted(set(sheet["review_id"]) - mine)
        if extra:
            raise ValueError(f"{path.name}: havuzda {name} için olmayan yorumlar var: {extra[:5]}")
        labels, counts = read_sheet(sheet, name, path.name)
        parts.append(labels)
        report[f"sheet_{name}"] = counts
        texts.update(zip(sheet["review_id"], sheet["text"], strict=True))
    if not parts:
        raise ValueError(f"{sheets_dir}: etiketleme_A.csv veya etiketleme_B.csv yok")
    llm_path = sheets_dir / f"etiketleme_{LLM_ANNOTATOR}.csv"
    if llm_path.exists():
        sheet = pd.read_csv(llm_path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        train = set(pool.loc[pool["split"] == "train", "review_id"])
        if outside := sorted(set(sheet["review_id"]) - train):
            raise ValueError(f"{llm_path.name}: yapay zekâ test yorumu etiketleyemez, yalnızca eğitim: {outside[:5]}")
        labels, counts = read_sheet(sheet, LLM_ANNOTATOR, llm_path.name)
        if twice := sorted(set(labels["review_id"]) & {r for part in parts for r in part["review_id"]}):
            raise ValueError(f"{llm_path.name}: bu yorumları bir kişi de etiketlemiş: {twice[:5]}")
        parts.append(labels)
        report[f"sheet_{LLM_ANNOTATOR}"] = counts
    raw = pd.concat(parts, ignore_index=True)

    both = raw.groupby("review_id")["annotator"].nunique()
    test = set(pool.loc[pool["split"] == "test", "review_id"])
    shared = sorted(r for r in both.index[both == 2] if r in test)
    kappa, disagreements = agreement(raw, shared)

    decisions_path = sheets_dir / "uzlasma.csv"
    previous = None
    if decisions_path.exists():
        previous = pd.read_csv(decisions_path, dtype=str, encoding="utf-8-sig",
                               keep_default_na=False)[["review_id", "aspect", "decision"]]
    merged = disagreements.merge(previous, on=["review_id", "aspect"], how="left")         if previous is not None else disagreements.assign(decision="")
    merged["decision"] = merged["decision"].fillna("")
    merged["text"] = merged["review_id"].map(texts)
    merged.to_csv(decisions_path, index=False, encoding="utf-8-sig")  # holds text: data/interim only

    gold, gold_report = build_gold(raw, pool, disagreements, merged, seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw.to_csv(out_dir / "reviews_labels_raw.csv", index=False)
    gold.to_csv(out_dir / "reviews_gold.csv", index=False)
    kappa.to_csv(out_dir / "kappa.csv", index=False, float_format="%.3f")
    return {**report, "shared_reviews": len(shared), "disagreements": len(disagreements),
            "undecided": int((merged["decision"] == "").sum()), **gold_report,
            "kappa": kappa.round(3).to_dict(orient="records")}


def train_nlp(gold_csv: Path, reviews_csv: Path, out: Path, seed: int = 491) -> dict:
    """TF-IDF + LR on the train split, thresholds on val, P/R/F1 on test (nlp/training.py)."""
    from greenchoice.nlp.training import train_tfidf

    gold = pd.read_csv(gold_csv, dtype={"review_id": str})
    reviews = pd.read_csv(reviews_csv, dtype={"review_id": str, "product_id": str})
    return train_tfidf(gold, reviews, out, seed)


def export_nlp_data(gold_csv: Path, reviews_csv: Path, out_dir: Path) -> dict:
    """One CSV per split for the Colab notebook: review_id, text, one 0/1 column per label.

    The files hold review text, so they stay in data/interim and are shared privately.
    """
    from greenchoice.nlp.dataset import TEXT_COLUMN, label_names, split_data

    gold = pd.read_csv(gold_csv, dtype={"review_id": str})
    reviews = pd.read_csv(reviews_csv, dtype={"review_id": str, "product_id": str})
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for split in ("train", "val", "test"):
        if not (gold["split"] == split).any():
            continue
        part, y = split_data(gold, reviews, split)
        table = pd.DataFrame(y.astype(int), columns=label_names())
        table.insert(0, "text", part[TEXT_COLUMN].to_numpy())
        table.insert(0, "review_id", part["review_id"].to_numpy())
        table.to_csv(out_dir / f"{split}.csv", index=False, encoding="utf-8")
        counts[split] = len(table)
    return {**counts, "out_dir": str(out_dir)}


def ahp(inputs: Path) -> dict:
    """AHP weights from the filled comparison files in a folder (scoring/ahp.py)."""
    from greenchoice.config import criteria_ids
    from greenchoice.scoring.ahp import ahp_report

    paths = sorted(inputs.glob("*.yaml"))
    if not paths:
        raise ValueError(f"{inputs}: doldurulmuş .yaml yok (şablon: data/templates/ahp_karsilastirma.yaml)")
    return ahp_report(paths, criteria_ids(), list(categories_config()["categories"]))


def sensitivity_report(db_file: Path) -> dict:
    """Ranking sensitivity and break-even electricity prices from a built database (B3.3)."""
    from greenchoice.scoring.sensitivity import breakeven_prices, breakeven_summary, sensitivity

    features = db.read_table("product_features", db_file)
    table = sensitivity(features)
    pairs = breakeven_prices(features)
    price = categories_config()["defaults"]["electricity_price_tl_per_kwh"]
    return {"rankings": table.to_dict(orient="records"),
            "breakeven": breakeven_summary(pairs, price).to_dict(orient="records")}


def label_rule_report(db_file: Path) -> dict:
    """How much the labels depend on the numbers in the label rule (decision 26)."""
    from greenchoice.scoring import label_rule

    features = db.read_table("product_features", db_file)
    tables = {"group_size": label_rule.share_stability(features),
              "review_count": label_rule.review_stability(features, db.read_table("reviews", db_file),
                                                          db.read_table("review_aspects", db_file)),
              "no_verdict": label_rule.low_data_share(features),
              "count_effect": label_rule.review_count_effect(features)}
    return {name: table.to_dict(orient="records") for name, table in tables.items()}


def eval_chat(db_file: Path, env_file: Path | None, repeat: int, out: Path | None,
              questions: str = "fixed") -> tuple[list, dict]:
    """Ask a question set to the configured Gemini model and grade it (decisions 25, 36). Needs the network."""
    from dataclasses import asdict

    # python-dotenv is what uvicorn --env-file uses for the server; the CLI reads the same file.
    from dotenv import dotenv_values

    from greenchoice.chat import eval_cases, eval_cases_100, evaluate
    from greenchoice.chat.llm import GeminiClient

    file_env = ({k: v for k, v in dotenv_values(env_file).items() if v is not None}
                if env_file is not None and env_file.exists() else {})
    # As with uvicorn --env-file, a value set in the shell wins over the file.
    settings = chat_settings({**file_env, **{k: v for k, v in os.environ.items() if v.strip()}})
    if not settings.api_key:
        raise SystemExit(f"GEMINI_API_KEY tanımlı değil: {env_file or '.env'} dosyasına yazın (bkz. .env.example).")
    if not db_file.exists():
        raise SystemExit(f"Veritabanı bulunamadı ({db_file}). Önce `greenchoice build` çalıştırın.")
    scores = db.read_table("scores", db_file).set_index("product_id")
    products = db.read_table("product_features", db_file).join(scores[["score", "label"]], on="product_id")
    categories = categories_config()["categories"]
    frames = {c: products[products["category"] == c] for c in categories}
    llm = GeminiClient(settings.api_key, settings.model, settings.timeout_s)
    pause = 60 / settings.max_per_minute
    cases = {"fixed": eval_cases.CASES, "new100": eval_cases_100.CASES_100}[questions]
    print(f"{len(cases) * repeat} soru, {settings.model}, aralarında {pause:.0f} sn bekleme", flush=True)
    results = evaluate.run_cases(frames, llm, cases, repeat=repeat, pause_s=pause,
                                 on_result=lambda done, total, r: print(evaluate.progress_line(done, total, r),
                                                                        flush=True))
    report = {"model": settings.model, "date_utc": datetime.now(UTC).date().isoformat(), "repeat": repeat,
              "questions": len(cases), **evaluate.summary(results)}
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {**report, "results": [asdict(r) for r in results]}
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return results, report


def check_pilot(products_csv: Path, eprel_csv: Path | None = None, out: Path | None = None) -> dict:
    products = load_pilot_list(products_csv)
    eprel = load_manual_eprel(eprel_csv) if eprel_csv else None
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        products[["product_id", "url", "category"]].to_csv(out, index=False)
    return pilot_report(products, eprel)


def import_sheets(xlsx: Path, out_dir: Path) -> dict[str, int]:
    """Excel -> CSV, then the same strict loaders the pipeline uses."""
    try:
        paths = export_csvs(xlsx, out_dir)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    try:
        pilot = load_pilot_list(paths["pilot"])
        eprel = load_manual_eprel(paths["eprel"])
    except ValueError as exc:
        raise SystemExit(f"{exc}\nExcel'deki satır = mesajdaki satır + 1 "
                         "(ortada boş satır varsa kayar). Düzeltip komutu tekrar çalıştır.") from exc
    return {paths["pilot"].name: len(pilot), paths["eprel"].name: len(eprel)}


def fetch_trendyol(urls: list[str], category: str, client=None) -> list[dict]:
    """Known Trendyol product pages -> product facts. Polite client; bs4 stays optional."""
    from greenchoice.collect.ecommerce import TrendyolSource

    source = TrendyolSource(client or PoliteClient())
    return [source.fetch_product(url, category) for url in urls]


def _backup(path: Path) -> Path:
    """Copies a file next to itself under a name not used yet, so no earlier copy is ever lost."""
    import shutil

    number = 1
    while (copy := path.with_name(f"{path.stem}.onceki{number}.csv")).exists():
        number += 1
    shutil.copy2(path, copy)
    return copy


def _merge_reviews(old: pd.DataFrame, new: pd.DataFrame) -> tuple[pd.DataFrame, int, int]:
    """Every old row stays; unseen reviews are added. The one exception: a text saved cut off
    ("Devamını Oku" not opened) is replaced when the page was saved again with the full text."""
    def cut_off(rows: pd.DataFrame) -> pd.Series:
        if "truncated" not in rows.columns:
            return pd.Series(False, index=rows.index)
        return rows["truncated"].astype(str).str.lower().eq("true")

    full = new[~cut_off(new)].set_index("review_id")
    completed = cut_off(old) & old["review_id"].isin(full.index)
    merged = old.copy()
    for column in ("text", "truncated"):
        if completed.any():
            merged.loc[completed, column] = merged.loc[completed, "review_id"].map(full[column]).astype(str)
    added = new[~new["review_id"].isin(set(old["review_id"]))]
    return pd.concat([merged, added.astype(object)], ignore_index=True), len(added), int(completed.sum())


def import_reviews(pages: Path, products: Path, out: Path) -> dict:
    """Saved review pages -> added to the reviews CSV; reviews already there (also those from
    `fetch-reviews` and `add-page-reviews`) are kept. Importing here keeps bs4 optional."""
    from greenchoice.collect.saved_pages import import_folder

    listed = pd.read_csv(products, dtype=str)
    aliases = {}
    if "review_page_id" in listed.columns:  # optional: id the review page shows, if different
        rows = listed.dropna(subset=["review_page_id"])
        aliases = dict(zip(rows["review_page_id"], rows["product_id"], strict=True))
    table, report = import_folder(pages, set(listed["product_id"]), aliases)
    table["review_source"] = "saved_page"
    backup, added, completed, combined = None, len(table), 0, table
    if out.exists():
        old = pd.read_csv(out, dtype=str, keep_default_na=False)
        if "review_source" not in old.columns:  # files from before decision 23 held only saved pages
            old["review_source"] = "saved_page"
        combined, added, completed = _merge_reviews(old, table)
        backup = _backup(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(out, index=False)
    return {"reviews": len(table), "added": added, "completed": completed, "total_reviews": len(combined),
            "out": str(out), "backup": str(backup) if backup else None, "products": report}


def import_listings(pages: Path, out: Path) -> dict:
    """Saved Hepsiburada search pages -> candidate products CSV. bs4 stays optional."""
    from greenchoice.collect.listing_pages import import_listings as read_folder

    table, report = read_folder(pages)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    return {**report, "out": str(out)}


def _crawl_shop(shop, label: str, categories: list[str] | None, out: Path, max_pages: int,
                client=None) -> dict:
    """A shop module's category pages -> one candidate CSV for select-candidates."""
    paths, ids = shop.targets(categories_config()["categories"])
    chosen = categories or list(paths)
    unknown = sorted(set(chosen) - set(paths))
    if unknown:
        raise ValueError(f"{label} kategori adresi tanımlı değil: {unknown}; tanımlılar: {sorted(paths)}")
    fetch = (client or PoliteClient()).get_text
    tables, report = [], {}
    for category in chosen:
        table, report[category] = shop.crawl_category(fetch, paths[category], ids, max_pages)
        tables.append(table)
    merged = (pd.concat(tables, ignore_index=True).drop_duplicates("product_id")
              .sort_values(["category", "rating_count"], ascending=[True, False], kind="stable"))
    out.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(out, index=False)
    return {"pages": report, "candidates": len(merged),
            "by_category": merged["category"].value_counts().to_dict(), "out": str(out)}


def crawl_trendyol(categories: list[str] | None, out: Path, max_pages: int, client=None) -> dict:
    """Trendyol category pages -> candidate products CSV (decision 21)."""
    from greenchoice.collect import trendyol_listing

    return _crawl_shop(trendyol_listing, "Trendyol", categories, out, max_pages, client)


def crawl_n11(categories: list[str] | None, out: Path, max_pages: int, client=None) -> dict:
    """n11 category pages -> candidate products CSV (decision 24)."""
    from greenchoice.collect import n11

    return _crawl_shop(n11, "n11", categories, out, max_pages, client)


def _product_details(client):
    """(url, category) -> facts from the product page of whichever shop the address belongs to."""
    from greenchoice.collect import n11
    from greenchoice.collect.ecommerce import TrendyolSource

    trendyol = TrendyolSource(client).fetch_product

    def read(url: str, category: str) -> dict:
        if url.startswith(n11.BASE):
            page = n11.product_page_url(url)
            return n11.parse_product_page(client.get_text(page), "", page)
        return trendyol(url, category)

    return read


def add_candidates(existing: Path, chosen: Path, crawled: list[Path] | Path | None, out: Path, review: Path,
                   fetch_details: bool = False, client=None) -> dict:
    """Chosen candidates -> a new, validated product list next to the old one (decision 22)."""
    from greenchoice.collect.additions import candidate_rows

    if out.exists():
        raise ValueError(f"{out} zaten var; eski listeyi korumak için başka bir --out adı verin")
    old = pd.read_csv(existing, dtype=str, keep_default_na=False)
    picked = pd.read_csv(chosen, dtype={"product_id": str})
    repeated = sorted(set(picked["product_id"]) & set(old["product_id"]))
    if repeated:
        raise ValueError(f"bu ürünler listede zaten var: {repeated}")
    if "model_code_source" not in old.columns:  # the workbook's codes were typed by a person
        old["model_code_source"] = old["model_code"].str.strip().ne("").map({True: "manual", False: ""})
    details = _product_details(client or PoliteClient()) if fetch_details else None
    files = [crawled] if isinstance(crawled, Path) else (crawled or [])
    listings = (pd.concat([pd.read_csv(f, dtype={"product_id": str}) for f in files], ignore_index=True)
                if files else None)
    rows, to_check, report = candidate_rows(picked, listings, details)
    # every contract column, so the list is complete even if the old file lacked optional ones
    combined = conform(pd.concat([old, rows.astype(object)], ignore_index=True), PRODUCT_COLUMNS)
    out.parent.mkdir(parents=True, exist_ok=True)
    draft = out.with_name(out.stem + ".draft.csv")
    combined.to_csv(draft, index=False)
    try:
        load_pilot_list(draft)  # the same strict checks as check-pilot and build
    except ValueError as exc:
        raise ValueError(f"{draft}: yeni liste doğrulanamadı: {exc}") from exc
    draft.replace(out)
    review.parent.mkdir(parents=True, exist_ok=True)
    to_check.to_csv(review, index=False, encoding="utf-8-sig")  # opened in Excel
    return {"added": rows["category"].value_counts().to_dict(), "total": len(combined), **report,
            "out": str(out), "review": str(review)}


def fetch_shop_reviews(products_csv: Path, reviews_csv: Path, all_products: bool = False,
                       client=None) -> dict:
    """Reviews the shops' allowed pages carry, added to reviews_csv: Trendyol photo reviews (decision
    23) and the three n11 product-page reviews (decision 24). The old file is copied next to it
    first; a review already in it is never added twice."""
    from greenchoice.collect import n11, trendyol_reviews

    products = pd.read_csv(products_csv, dtype=str, keep_default_na=False)
    old = (pd.read_csv(reviews_csv, dtype=str, keep_default_na=False) if reviews_csv.exists()
           else pd.DataFrame(columns=trendyol_reviews.REVIEW_COLUMNS))
    if "review_source" not in old.columns:  # every review so far came from saved pages (decision 17)
        old["review_source"] = "saved_page"
    readers = {"trendyol": trendyol_reviews.fetch_reviews, "n11": n11.fetch_reviews}
    shops = products[products["source"].isin(readers)]
    targets = shops if all_products else shops[~shops["product_id"].isin(set(old["product_id"]))]
    fetch = (client or PoliteClient()).get_text
    tables, report = [], {"products_targeted": len(targets), "by_shop": {}}
    for shop, rows in targets.groupby("source", sort=True):
        table, report["by_shop"][shop] = readers[shop](fetch, rows[["product_id", "url"]])
        tables.append(table)
    new = (pd.concat(tables, ignore_index=True) if tables
           else pd.DataFrame(columns=trendyol_reviews.REVIEW_COLUMNS))
    fresh = new[~new["review_id"].isin(set(old["review_id"]))]
    backup = _backup(reviews_csv) if reviews_csv.exists() else None
    reviews_csv.parent.mkdir(parents=True, exist_ok=True)
    combined = pd.concat([old, fresh.astype(object)], ignore_index=True)
    combined.to_csv(reviews_csv, index=False)
    no_reviews = sorted(set(targets["product_id"]) - set(combined["product_id"]))
    failed = {pid: why for r in report["by_shop"].values() for pid, why in r["failed"].items()}
    return {**report, "products_read": sum(r["products_read"] for r in report["by_shop"].values()),
            "reviews": len(new), "failed": failed, "added": len(fresh),
            "already_known": len(new) - len(fresh), "total_reviews": len(combined),
            "products_still_without_reviews": len(no_reviews), "out": str(reviews_csv),
            "backup": str(backup) if backup else None}


def add_page_reviews(products_csv: Path, crawled_csv: Path, reviews_csv: Path, client=None) -> dict:
    """Adds the reviews inside Trendyol product pages, also for the same model sold elsewhere
    (decision 29). The old file is copied next to it first, under a name not used yet."""
    from greenchoice.collect.page_reviews import fetch_page_reviews, find_twins

    products = pd.read_csv(products_csv, dtype=str, keep_default_na=False)
    old = pd.read_csv(reviews_csv, dtype=str, keep_default_na=False)
    pairs = find_twins(products, pd.read_csv(crawled_csv))
    new, report = fetch_page_reviews((client or PoliteClient()).get_text, products, pairs, old)
    backup = _backup(reviews_csv)
    combined = pd.concat([old, new.astype(object)], ignore_index=True)
    combined.to_csv(reviews_csv, index=False)
    pairs.to_csv(reviews_csv.with_name("yorum_eslesme.csv"), index=False, encoding="utf-8-sig")
    return {**report, "total_reviews": len(combined), "out": str(reviews_csv), "backup": str(backup)}


def select_candidates(listings: list[Path] | Path | None, trendyol: Path | None, existing: Path, out: Path,
                      target: int, brand_cap: int, min_ratings: int) -> dict:
    """Candidate tables -> the products to add (decision 17c). Rules: collect/selection.py."""
    from greenchoice.collect.selection import pool_from_sources, select_products

    files = [listings] if isinstance(listings, Path) else (listings or [])
    pool = pool_from_sources(pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else None,
                             json.loads(trendyol.read_text(encoding="utf-8")) if trendyol else None)
    chosen, report = select_products(pool, pd.read_csv(existing), target, min_ratings, brand_cap)
    out.parent.mkdir(parents=True, exist_ok=True)
    chosen.assign(model_codes=chosen["model_codes"].map(" | ".join)).to_csv(out, index=False)
    return report


def train_scorer_files(gold: Path, database: Path | None, out_dir: Path) -> dict:
    """Gold product labels + build output -> model comparison, best model and SHAP values on disk."""
    import joblib

    from greenchoice.scoring.ml import train_scorer

    report, model, values = train_scorer(db.read_table("product_features", database),
                                         db.read_table("scores", database), pd.read_csv(gold, dtype=str))
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out_dir / "model.joblib")
    values.round(3).to_csv(out_dir / "shap_values.csv", index_label="product_id")
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return {**report, "out_dir": str(out_dir)}


def annotation_pool(reviews: Path, products: Path, out_dir: Path, seed: int,
                    force: bool = False) -> dict:
    """Raw reviews -> annotation manifest and one sheet per annotator (nlp/pool.py)."""
    from greenchoice.nlp.pool import ANNOTATORS, PoolPlan, annotation_sheet, select_pool

    manifest = out_dir / "pool.csv"
    if manifest.exists() and not force:
        raise ValueError(f"{manifest} zaten var. Etiketleme başladıysa havuzu değiştirmeyin; "
                         "yine de yeniden seçmek için --force")
    cleaned = clean_reviews(pd.read_csv(reviews, dtype={"review_id": str, "product_id": str}))
    pool, report = select_pool(cleaned, pd.read_csv(products, dtype=str), PoolPlan(seed=seed))
    out_dir.mkdir(parents=True, exist_ok=True)
    pool.to_csv(manifest, index=False)
    for name in ANNOTATORS:
        sheet = annotation_sheet(pool, cleaned, name, seed)
        # utf-8-sig so that Excel shows Turkish letters correctly
        sheet.to_csv(out_dir / f"etiketleme_{name}.csv", index=False, encoding="utf-8-sig")
        report[f"sheet_{name}"] = len(sheet)
    return {**report, "out_dir": str(out_dir), "seed": seed}


def new_test_pool(old_pool: Path, reviews: Path, products: Path, out_dir: Path, seed: int) -> dict:
    """A second random test: manifest and one sheet per annotator (nlp/pool.py)."""
    from greenchoice.nlp.pool import ANNOTATORS, annotation_sheet, select_new_test

    if (out_dir / "pool.csv").exists():
        raise ValueError(f"{out_dir / 'pool.csv'} zaten var; seçilen test yorumları değiştirilmez")
    cleaned = clean_reviews(pd.read_csv(reviews, dtype={"review_id": str, "product_id": str}))
    used = set(pd.read_csv(old_pool, dtype=str)["review_id"])
    pool = select_new_test(cleaned, pd.read_csv(products, dtype=str), used, seed=seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ANNOTATORS:
        annotation_sheet(pool, cleaned, name, seed).to_csv(
            out_dir / f"etiketleme_{name}.csv", index=False, encoding="utf-8-sig")
    pool.to_csv(out_dir / "pool.csv", index=False)
    return {"test": len(pool), "categories": pool["category"].value_counts().to_dict(),
            "out_dir": str(out_dir), "seed": seed}


def extend_train(gold: Path, out: Path) -> dict:
    """Old test reviews join train and val; only for models measured on a new test (nlp/labels.py)."""
    from greenchoice.nlp.labels import test_into_train

    table = test_into_train(pd.read_csv(gold, dtype={"review_id": str}))
    table.to_csv(out, index=False)
    return {**table.groupby("split")["review_id"].nunique().to_dict(), "out": str(out)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="greenchoice")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="Pipeline'ı çalıştırıp SQLite veritabanını üret")
    b.add_argument("--source", default="sample", help="sample | interim | klasör yolu")
    b.add_argument("--eprel", type=Path, default=None, help="EPREL CSV (isteğe bağlı)")
    b.add_argument("--db", type=Path, default=None, help="Çıktı veritabanı yolu")
    b.add_argument("--nlp", default="rule", help="rule | rule_v1 | tfidf | berturk | hybrid")
    b.add_argument("--nlp-model", type=Path, default=None,
                   help="tfidf: models/tfidf_lr_v0.joblib, berturk: model klasörü")

    tn = sub.add_parser("train-nlp", help="TF-IDF + LR aspect modelini altın etiketlerle eğit")
    tn.add_argument("--gold", type=Path, default=Path("data/annotations/reviews_gold.csv"))
    tn.add_argument("--reviews", type=Path, default=Path("data/interim/reviews.csv"))
    tn.add_argument("--out", type=Path, default=Path("models/tfidf_lr_v0.joblib"))

    nt = sub.add_parser("new-test-pool", help="İkinci test için 100 yeni rastgele yorum seç, tabloları yaz")
    nt.add_argument("--old-pool", type=Path, default=Path("data/interim/etiketleme_v2/pool.csv"))
    nt.add_argument("--reviews", type=Path, default=Path("data/interim/reviews.csv"))
    nt.add_argument("--products", type=Path, default=Path("data/interim/products.csv"))
    nt.add_argument("--out-dir", type=Path, default=Path("data/interim/etiketleme_v3"))
    nt.add_argument("--seed", type=int, default=493)

    et = sub.add_parser("extend-train", help="Eski test yorumlarını eğitime kat (yalnızca yeni test varsa)")
    et.add_argument("--gold", type=Path, default=Path("data/annotations/reviews_gold.csv"))
    et.add_argument("--out", type=Path, default=Path("data/annotations/reviews_gold_v2.csv"))

    ex = sub.add_parser("export-nlp-data", help="Colab BERTurk eğitimi için train/val/test CSV'leri")
    ex.add_argument("--gold", type=Path, default=Path("data/annotations/reviews_gold.csv"))
    ex.add_argument("--reviews", type=Path, default=Path("data/interim/reviews.csv"))
    ex.add_argument("--out-dir", type=Path, default=Path("data/interim/nlp_egitim"))
    b.add_argument("--energy-labels", type=Path, default=Path("data/manual/energy_labels.csv"),
                   help="üretici enerji etiketlerinden elle okunan değerler (dosya yoksa atlanır)")

    e = sub.add_parser("eval-nlp", help="NLP baseline'ını altın etiketlerle değerlendir")
    e.add_argument("--gold", type=Path, default=Path("data/annotations/reviews_gold.csv"))
    e.add_argument("--reviews", type=Path, default=Path("data/interim/reviews.csv"))
    e.add_argument("--split", default="test", help="test | val | train")
    e.add_argument("--nlp", default="rule", help="rule | rule_v1 | tfidf | berturk | hybrid")
    e.add_argument("--nlp-model", type=Path, default=None, help="tfidf ve berturk için eğitilmiş model")

    de = sub.add_parser("decide", help="İki kişinin farklı etiketlerine tarayıcıda birlikte karar ver")
    de.add_argument("--sheet", type=Path, required=True,
                    help="data/interim/etiketleme_v2/uzlasma.csv veya .../urun_etiketleme_v2/urun_uzlasma.csv")
    de.add_argument("--port", type=int, default=8768)
    de.add_argument("--no-browser", action="store_true", help="tarayıcıyı kendiliğinden açma")

    cl = sub.add_parser("collect-labels", help="Doldurulan etiketleme tablolarından kappa ve altın etiket")
    cl.add_argument("--sheets-dir", type=Path, default=Path("data/interim/etiketleme_v2"))
    cl.add_argument("--out-dir", type=Path, default=Path("data/annotations"))
    cl.add_argument("--seed", type=int, default=491)

    lt = sub.add_parser("label-tool", help="Etiketleme tablosunu tarayıcıda tıklayarak doldur")
    lt.add_argument("--sheet", type=Path, required=True,
                    help="ör. data/interim/etiketleme_v2/etiketleme_A.csv")
    lt.add_argument("--port", type=int, default=8765)
    lt.add_argument("--no-browser", action="store_true", help="tarayıcıyı kendiliğinden açma")

    pp = sub.add_parser("product-pool", help="Elle etiketlenecek ürünleri seç, iki kişinin tablosunu yaz")
    pp.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")
    pp.add_argument("--out-dir", type=Path, default=Path("data/interim/urun_etiketleme_v2"))
    pp.add_argument("--per-category", type=int, default=75)
    pp.add_argument("--seed", type=int, default=491)

    lp = sub.add_parser("label-products", help="Ürünleri tarayıcıda etiketle (skor gösterilmez)")
    lp.add_argument("--sheet", type=Path, required=True,
                    help="ör. data/interim/urun_etiketleme_v2/urun_etiket_A.csv")
    lp.add_argument("--port", type=int, default=8766)
    lp.add_argument("--no-browser", action="store_true", help="tarayıcıyı kendiliğinden açma")

    cp = sub.add_parser("collect-product-labels", help="İki ürün tablosundan uyum ve altın etiket")
    cp.add_argument("--sheets-dir", type=Path, default=Path("data/interim/urun_etiketleme_v2"))
    cp.add_argument("--out-dir", type=Path, default=Path("data/annotations"))

    ts = sub.add_parser("train-scorer", help="ML modellerini şimdiki skorla karşılaştır, SHAP hesapla")
    ts.add_argument("--gold", type=Path, default=Path("data/annotations/product_gold.csv"))
    ts.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")
    ts.add_argument("--out-dir", type=Path, default=Path("models/scorer"))

    sp = sub.add_parser("study-pairs", help="Kullanıcı çalışmasının ürün çiftlerini seç ve dondur")
    sp.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")
    sp.add_argument("--out-dir", type=Path, default=Path("data/interim/kullanici_calismasi"))
    sp.add_argument("--seed", type=int, default=492)

    st = sub.add_parser("study-tool", help="Kullanıcı çalışması oturumunu tarayıcıda yürüt")
    st.add_argument("--who", choices=["A", "B", "deneme"], required=True,
                    help="araştırmacı; deneme kayıtları ayrı dosyaya yazılır")
    st.add_argument("--dir", type=Path, default=Path("data/interim/kullanici_calismasi"))
    st.add_argument("--port", type=int, default=8767)
    st.add_argument("--no-browser", action="store_true", help="tarayıcıyı kendiliğinden açma")

    sf = sub.add_parser("study-form", help="Kullanıcı çalışmasını Google Form olarak kuran betiği üret")
    sf.add_argument("--dir", type=Path, default=Path("data/interim/kullanici_calismasi"))
    sf.add_argument("--browser", default=None, help="Chrome veya Edge yolu (varsayılan: kendisi bulur)")
    si = sub.add_parser("study-form-import", help="Google Form'dan indirilen CSV'yi sonuç tablosuna çevir")
    si.add_argument("--csv", type=Path, required=True)
    si.add_argument("--dir", type=Path, default=Path("data/interim/kullanici_calismasi"))
    sr = sub.add_parser("study-report", help="Kullanıcı çalışmasının sonuçlarını analiz planına göre hesapla")
    sr.add_argument("--dir", type=Path, default=Path("data/interim/kullanici_calismasi"))

    m = sub.add_parser("make-sheets", help="Boş veri toplama Excel dosyasını üret")
    m.add_argument("--out", type=Path, default=Path("data/raw/veri_toplama.xlsx"))

    i = sub.add_parser("import-sheets", help="Doldurulmuş Excel'i pilot ve EPREL CSV'lerine çevir")
    i.add_argument("--xlsx", type=Path, default=Path("data/raw/veri_toplama.xlsx"))
    i.add_argument("--out-dir", type=Path, default=Path("data/raw"))

    t = sub.add_parser("fetch-trendyol", help="Bilinen Trendyol ürün sayfalarını nazikçe oku (JSON)")
    t.add_argument("--url", nargs="+", required=True, help="Trendyol ürün sayfası adres(ler)i")
    t.add_argument("--category", required=True, help="refrigerator | washing_machine")

    li = sub.add_parser("import-listings", help="Kaydedilen Hepsiburada arama sayfalarından aday ürün listesi")
    li.add_argument("--pages", type=Path, default=Path("data/raw/listeleme_sayfalari"))
    li.add_argument("--out", type=Path, default=Path("data/interim/aday_urunler.csv"))

    cr = sub.add_parser("crawl-trendyol", help="Trendyol kategori sayfalarından aday ürün listesi (karar 21)")
    cr.add_argument("--category", nargs="+", default=None, help="refrigerator | washing_machine (varsayılan: ikisi)")
    cr.add_argument("--max-pages", type=int, default=60, help="kategori başına en fazla sayfa (36 ürün/sayfa)")
    cr.add_argument("--out", type=Path, default=Path("data/interim/trendyol_adaylar.csv"))

    cn = sub.add_parser("crawl-n11", help="n11 kategori sayfalarından aday ürün listesi (karar 24)")
    cn.add_argument("--category", nargs="+", default=None, help="refrigerator | washing_machine (varsayılan: ikisi)")
    cn.add_argument("--max-pages", type=int, default=60, help="kategori başına en fazla sayfa (20 ürün/sayfa)")
    cn.add_argument("--out", type=Path, default=Path("data/interim/n11_adaylar.csv"))

    ad = sub.add_parser("add-candidates", help="Seçilen adayları yeni bir ürün listesine ekle (karar 22)")
    ad.add_argument("--existing", type=Path, default=Path("data/raw/pilot_products.csv"))
    ad.add_argument("--chosen", type=Path, default=Path("data/interim/secilen_urunler.csv"))
    ad.add_argument("--crawled", type=Path, nargs="+", default=[Path("data/interim/trendyol_adaylar.csv")],
                    help="crawl-trendyol / crawl-n11 çıktıları; enerji sınıfı buradan gelir")
    ad.add_argument("--out", type=Path, default=Path("data/raw/pilot_products_v5.csv"))
    ad.add_argument("--review", type=Path, default=Path("data/interim/model_kodu_kontrol.csv"),
                    help="birden fazla aday model kodu olan ürünler")
    ad.add_argument("--fetch-details", action="store_true",
                    help="kapasite ve garantiyi ürün sayfalarından oku (ürün başına bir istek, 2 sn arayla)")

    fr = sub.add_parser("fetch-reviews", help="Trendyol (fotoğraflı, karar 23) ve n11 (ürün sayfası, karar 24) yorumları")
    fr.add_argument("--products", type=Path, default=INTERIM_DIR / "products.csv")
    fr.add_argument("--reviews", type=Path, default=INTERIM_DIR / "reviews.csv",
                    help="yorumlar bu dosyaya eklenir; eskisi <ad>.onceki<no>.csv olarak saklanır")
    fr.add_argument("--all-products", action="store_true",
                    help="yorumu olan ürünlere de bak (varsayılan: yalnızca yorumu olmayanlar)")

    pr = sub.add_parser("add-page-reviews", help="Trendyol ürün sayfasındaki yorumlar, aynı modelin ilanları dahil (karar 29)")
    pr.add_argument("--products", type=Path, default=INTERIM_DIR / "products.csv")
    pr.add_argument("--crawled", type=Path, default=INTERIM_DIR / "trendyol_adaylar.csv",
                    help="crawl-trendyol çıktısı; başka mağazadaki aynı modeller burada aranır")
    pr.add_argument("--reviews", type=Path, default=INTERIM_DIR / "reviews.csv",
                    help="yorumlar bu dosyaya eklenir; eskisi <ad>.onceki<no>.csv olarak saklanır")

    s = sub.add_parser("select-candidates", help="Aday ürünlerden listeye eklenecekleri seç (karar 17c)")
    s.add_argument("--listings", type=Path, nargs="+", default=None,
                   help="import-listings / crawl-trendyol / crawl-n11 çıktıları (CSV, bir ya da daha çok)")
    s.add_argument("--trendyol", type=Path, default=None, help="fetch-trendyol çıktısı (JSON)")
    s.add_argument("--existing", type=Path, default=Path("data/raw/pilot_products.csv"))
    s.add_argument("--out", type=Path, default=Path("data/interim/secilen_urunler.csv"))
    s.add_argument("--target", type=int, default=40, help="kategori başına hedef ürün sayısı")
    s.add_argument("--brand-cap", type=int, default=12, help="kategori başına marka başına en fazla ürün")
    s.add_argument("--min-ratings", type=int, default=30)

    c = sub.add_parser("check-pilot", help="Pilot ürün listesini doğrula, EPREL kapsamını raporla")
    c.add_argument("--products", type=Path, required=True, help="Pilot ürün listesi CSV")
    c.add_argument("--eprel", type=Path, default=None, help="Elle toplanan EPREL CSV (isteğe bağlı)")
    c.add_argument("--out", type=Path, default=None,
                   help="Kişi A'ya verilecek product_id, url, category dosyası")

    r = sub.add_parser("import-reviews", help="Tarayıcıdan kaydedilen yorum sayfalarını yorum dosyasına ekle (eskiler korunur)")
    r.add_argument("--pages", type=Path, default=Path("data/raw/yorum_sayfalari"))
    r.add_argument("--products", type=Path, default=Path("data/interim/pilot_products.csv"))
    r.add_argument("--out", type=Path, default=Path("data/interim/reviews.csv"))

    a = sub.add_parser("annotation-pool", help="Etiketlenecek yorumları seç, etiketçi tablolarını yaz")
    a.add_argument("--reviews", type=Path, default=Path("data/interim/reviews.csv"))
    a.add_argument("--products", type=Path, default=Path("data/interim/products.csv"))
    a.add_argument("--out-dir", type=Path, default=Path("data/interim/etiketleme_v2"))
    a.add_argument("--seed", type=int, default=491)
    a.add_argument("--force", action="store_true", help="var olan havuzun üstüne yaz")

    ah = sub.add_parser("ahp", help="İkili karşılaştırma dosyalarından AHP ağırlıkları ve tutarlılık")
    ah.add_argument("--inputs", type=Path, default=Path("data/annotations/ahp"))

    se = sub.add_parser("sensitivity", help="Varsayımlar değişince sıralama ne kadar değişiyor (B3.3)")
    se.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")

    lr = sub.add_parser("label-rule", help="Öneri etiketinin sınırları (karar 26) ne kadar güvenilir")
    lr.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")

    ev = sub.add_parser("eval-chat", help="Asistanı sabit sorularla dene, doğruluğu raporla (ağ ve anahtar ister)")
    ev.add_argument("--db", type=Path, default=None, help="build çıktısı (varsayılan: data/processed)")
    ev.add_argument("--env-file", type=Path, default=Path(".env"), help="GEMINI_* ayarları (varsayılan: .env)")
    ev.add_argument("--repeat", type=int, choices=range(1, 6), default=1, metavar="1-5",
                    help="Her soru kaç kez sorulsun (tutarlılık için)")
    ev.add_argument("--out", type=Path, default=None, help="Sonuçların JSON dosyası (isteğe bağlı)")
    ev.add_argument("--questions", choices=("fixed", "new100"), default="fixed",
                    help="fixed: küçük sabit set (karar 25); new100: 23.12.2026'da dondurulan 100 soru (karar 36)")

    args = parser.parse_args(argv)
    if args.cmd == "build":
        source = SOURCES.get(args.source, Path(args.source))
        labels = args.energy_labels if args.energy_labels.exists() else None
        try:
            summary = build(source, args.db or db_path(), args.eprel, args.nlp, args.nlp_model, labels)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif args.cmd in ("new-test-pool", "extend-train"):
        try:
            report = (extend_train(args.gold, args.out) if args.cmd == "extend-train" else
                      new_test_pool(args.old_pool, args.reviews, args.products, args.out_dir, args.seed))
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd in ("train-nlp", "export-nlp-data"):
        try:
            if args.cmd == "train-nlp":
                report = train_nlp(args.gold, args.reviews, args.out)
            else:
                report = export_nlp_data(args.gold, args.reviews, args.out_dir)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "eval-nlp":
        try:
            table = eval_nlp(args.gold, args.reviews, args.split, args.nlp, args.nlp_model)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(table.to_string(index=False, float_format="%.3f"))
    elif args.cmd == "collect-labels":
        try:
            report = collect_labels(args.sheets_dir, args.out_dir, args.seed)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "label-tool":
        from greenchoice.nlp.label_tool import LabelSheet, serve

        try:
            serve(LabelSheet(args.sheet), args.port, open_browser=not args.no_browser)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
    elif args.cmd == "label-products":
        from greenchoice.nlp.label_tool import serve
        from greenchoice.product_labels import ProductSheet

        try:
            serve(ProductSheet(args.sheet), args.port, open_browser=not args.no_browser)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
    elif args.cmd == "decide":
        from greenchoice.decisions import DecisionSheet
        from greenchoice.nlp.label_tool import serve

        try:
            serve(DecisionSheet(args.sheet), args.port, open_browser=not args.no_browser)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
    elif args.cmd == "study-report":
        from greenchoice.study_analysis import write_report

        try:
            report = write_report(args.dir)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd in ("study-form", "study-form-import"):
        from greenchoice.study_form import import_answers, write_form

        try:
            report = (write_form(args.dir, args.browser) if args.cmd == "study-form"
                      else import_answers(args.dir, args.csv))
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "study-pairs":
        from greenchoice.study import build_study, write_study

        try:
            tables = [db.read_table(t, args.db) for t in ("product_features", "scores", "products")]
            report = write_study(build_study(*tables, seed=args.seed), args.out_dir)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "study-tool":
        from greenchoice.nlp.label_tool import serve
        from greenchoice.study import StudySessions

        try:
            serve(StudySessions(args.dir, args.who), args.port, open_browser=not args.no_browser)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
    elif args.cmd == "collect-product-labels":
        from greenchoice.product_labels import collect

        try:
            report = collect(args.sheets_dir, args.out_dir)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "train-scorer":
        try:
            report = train_scorer_files(args.gold, args.db, args.out_dir)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "product-pool":
        from greenchoice.product_labels import write_pool

        try:
            report = write_pool(db.read_table("products", args.db), db.read_table("reviews", args.db),
                                categories_config()["categories"], args.out_dir, args.per_category,
                                seed=args.seed)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "make-sheets":
        build_template(args.out)
        print(f"Excel şablonu yazıldı: {args.out}")
    elif args.cmd == "import-sheets":
        for name, count in import_sheets(args.xlsx, args.out_dir).items():
            print(f"{name}: {count} satır")
    elif args.cmd == "select-candidates":
        try:
            report = select_candidates(args.listings, args.trendyol, args.existing, args.out,
                                       args.target, args.brand_cap, args.min_ratings)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "import-listings":
        try:
            report = import_listings(args.pages, args.out)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd in ("crawl-trendyol", "crawl-n11"):
        crawl = crawl_trendyol if args.cmd == "crawl-trendyol" else crawl_n11
        try:
            report = crawl(args.category, args.out, args.max_pages)
        except (ValueError, OSError) as exc:  # OSError: robots.txt refusal, HTTP and network errors
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "add-candidates":
        try:
            report = add_candidates(args.existing, args.chosen, args.crawled, args.out, args.review,
                                    args.fetch_details)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "fetch-reviews":
        try:
            report = fetch_shop_reviews(args.products, args.reviews, args.all_products)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "add-page-reviews":
        try:
            report = add_page_reviews(args.products, args.crawled, args.reviews)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "fetch-trendyol":
        try:
            products = fetch_trendyol(args.url, args.category)
        except (ValueError, PermissionError) as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(products, ensure_ascii=False, indent=2))
    elif args.cmd == "check-pilot":
        try:
            report = check_pilot(args.products, args.eprel, args.out)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "eval-chat":
        from greenchoice.chat.evaluate import format_table

        results, report = eval_chat(args.db or db_path(), args.env_file, args.repeat, args.out,
                                    args.questions)
        print(format_table(results))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "sensitivity":
        report = sensitivity_report(args.db or db_path())
        table = pd.DataFrame(report["rankings"]).pivot(
            index="scenario", columns="category", values=["kendall_tau", "top10_overlap", "labels_changed"])
        print(table.to_string())
        print()
        print(pd.DataFrame(report["breakeven"]).to_string(index=False))
    elif args.cmd == "label-rule":
        for name, rows in label_rule_report(args.db or db_path()).items():
            print(f"\n{name}\n{pd.DataFrame(rows).to_string(index=False)}")
    elif args.cmd == "ahp":
        try:
            report = ahp(args.inputs)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "import-reviews":
        try:
            report = import_reviews(args.pages, args.products, args.out)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.cmd == "annotation-pool":
        try:
            report = annotation_pool(args.reviews, args.products, args.out_dir, args.seed, args.force)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
