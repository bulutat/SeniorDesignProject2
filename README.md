# GreenChoice

AI-based decision support for sustainable and informed product choice.
COMP 491 senior design project, 2026–2027 Fall. Authors: Atahan Bulut, Ali Rubar Kal.
Advisor: Tuna Çakar.

GreenChoice scores products by more than price: energy consumption, long-term cost of
ownership, durability and user experience from reviews. It also explains why a product
received its score. The current scope is two categories (refrigerators and washing
machines) and a prototype, not a real-time marketplace system.

> **Status: skeleton.** The pipeline, API and UI run end to end on the **synthetic** data in
> `data/sample/`. Real data collection, BERTurk, ML models and SHAP are placeholders.
> Details: [Progress](#progress-and-changelog).

## Architecture

Two parts:

1. **Offline pipeline** (`greenchoice build`): collects and cleans data, analyses reviews,
   computes scores and explanations, and writes everything to one SQLite file.
2. **Service** (FastAPI + React): only reads that database. The one computation it does is
   re-scoring with user-chosen weights (a cheap weighted sum).

```
sources (e-commerce, EPREL)
   -> collect -> preprocess (clean, EPREL match, TCO)
   -> nlp (aspect extraction) -> nlp.aggregate (per-product review features)
   -> scoring.criteria (0-1 sub-scores) -> scoring (weighted / ML) -> explain
   -> SQLite (products, reviews, review_aspects, product_features, scores)
   -> FastAPI -> React UI
```

Scoring (`weighted_v0`): six criteria (energy efficiency, lifetime cost, durability,
service and failures, price advantage, satisfaction), each scaled to 0-1, combined with
per-category weights from `config/categories.yaml`. The top 25% of a category is *recommended*, the
bottom 25% *not recommended*; products with fewer than 5 reviews stay neutral, marked as low data (decision 26). Missing criteria are filled with the category
median and are never used in explanations.

More: [docs/architecture.md](docs/architecture.md) (in Turkish).

## Folder structure

```
config/          categories, criteria weights, aspect key phrases (YAML)
data/
  sample/        synthetic example data (committed)
  annotations/   manual labels (committed)
  templates/     empty CSV templates for hand-collected data (committed)
  raw/ interim/ processed/   collected and generated data (not committed, except the
                             hand-off list data/interim/pilot_products.csv)
docs/            architecture, data and API contracts, decisions, source review, schedule
frontend/        React + Vite UI (texts in src/i18n/: tr, en, de; styles in src/styles/; three.js
                 parts in src/scene3d/, used by components/splash/ and components/transition/;
                 unit tests of the pure functions in tests/)
notebooks/       exploration notebooks
src/greenchoice/
  collect/       data collection: candidate products from Trendyol category pages
                 (trendyol_listing.py), reviews from browser-saved pages (saved_pages.py), EPREL
                 EPREL CSV loader with strict validation (eprel_manual.py)
  preprocess/    cleaning, EPREL matching, TCO
  nlp/           aspect extraction, aggregation, P/R/F1 evaluation
  scoring/       criteria sub-scores, weighted baseline, ML comparison
  explain/       explanation sentences
  api/           FastAPI app
  i18n.py        interface languages (tr, en, de) for names, labels, explanations
  pipeline.py    command line entry point (`greenchoice`)
tests/           pytest
```

## Setup

Requires Python 3.11+, Node.js 20+ and Git.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev,ml,scrape]"

cd frontend
npm install
```

Optional, large download for BERTurk (stage 2): `pip install -e ".[nlp]"`

## Run

```bash
greenchoice build                                  # build the database from data/sample
uvicorn greenchoice.api.main:app --reload          # API at http://localhost:8000/docs
cd frontend && npm run dev                         # UI at http://localhost:5173
```

With real data: `greenchoice build --source interim --eprel data/raw/eprel_manual.csv`

Shopping assistant (decision 25): the chat button at the bottom right answers its quick actions
from our own data with no key. Free questions go to Google Gemini and need a key on the server
only: copy `.env.example` to `.env`, put the key after `GEMINI_API_KEY=` and start the API with
`uvicorn greenchoice.api.main:app --reload --env-file .env`. The key never goes into the repo,
the frontend or a log.

To measure how often the assistant is right (needs the network and the same `.env`):
`greenchoice eval-chat --repeat 3 --out data/processed/chat_eval.json`. It asks 25 fixed
questions, computes the right answer of each from the database and prints a table with the
accuracy; the JSON keeps the replies for the report. It is not part of `pytest`.
`--questions new100` asks the 100 questions frozen on 23.12.2026 instead (`docs/asistan-olcumu.md`).

Hand-collected data is entered in `data/raw/veri_toplama.xlsx` (template:
`data/templates/veri_toplama.xlsx`, guide: `docs/veri-toplama-excel.md`), then converted:
`greenchoice import-sheets --xlsx data/raw/veri_toplama.xlsx --out-dir data/raw`

Candidate products straight from Trendyol's category pages (decision 21): every page of both
categories is read politely (robots.txt checked, at least 2 s between requests, disk cache), about
80 requests and a few minutes. Search, sorting and filters are disallowed there and never used.
The output has the same columns as `import-listings` plus `energy_class`, so it feeds
`select-candidates` directly:

```bash
greenchoice crawl-trendyol                                  # -> data/interim/trendyol_adaylar.csv
greenchoice select-candidates --listings data/interim/trendyol_adaylar.csv --existing data/raw/pilot_products.csv --target 100 --brand-cap 25
greenchoice add-candidates --fetch-details                  # -> data/raw/pilot_products_v5.csv
```

`add-candidates` (decision 22) writes a new product list next to the old one: old rows unchanged,
chosen products added with the energy class from the category page and, with `--fetch-details`,
capacity and warranty from each product page (one polite request per product). A model code is
taken from the title only when the title names exactly one; products with two candidate codes are
listed in `data/interim/model_kodu_kontrol.csv`. `model_code_source` says `manual` or `title`. The
new list must pass the same checks as `check-pilot` before it is written. Then use it like the old
list: copy it to `data/interim/products.csv` and run `build`.

Reviews for the new products (decision 23): the review service is disallowed, but each product's
review page carries its photo reviews in the HTML (up to 30 photos, 11-20 reviews on the pages
checked). `fetch-reviews` reads them for Trendyol products that have no reviews yet, adds them to
`data/interim/reviews.csv` (the old file is kept as `reviews.onceki<n>.csv`, nothing is added twice,
names are never stored) and marks them `review_source = photo`:

```bash
greenchoice fetch-reviews                                   # then: greenchoice build --source interim
```

A second shop (decision 24): n11's category and product pages are allowed by its robots.txt.
`crawl-n11` reads both categories; `select-candidates` takes both candidate files at once and keeps
one listing per model (the one with more ratings); `add-candidates --fetch-details` reads the n11
product page for the 1-5 rating and the marked 2021 energy class, and `fetch-reviews` takes its
three on-page reviews (`review_source = n11_page`):

```bash
greenchoice crawl-n11                                       # -> data/interim/n11_adaylar.csv
greenchoice select-candidates --listings data/interim/trendyol_adaylar.csv data/interim/n11_adaylar.csv \
    --existing data/raw/pilot_products_v5.csv --target 200 --brand-cap 50 --min-ratings 10
```

Check the pilot product list (and its EPREL coverage) before handing it over:
`greenchoice check-pilot --products data/raw/pilot_products.csv --eprel data/raw/eprel_manual.csv --out data/interim/pilot_products.csv`

Reviews come from pages saved by hand in a normal browser, because the sites do not allow
automated collection (`docs/kaynak-inceleme.md`). This command only reads local files and never
extracts usernames; guide: `docs/yorum-toplama.md`:
`greenchoice import-reviews --pages data/raw/yorum_sayfalari --out data/interim/reviews.csv`

Choose the reviews to annotate and write one sheet per annotator (`nlp/pool.py`). Sheets contain
review text and stay in `data/interim/etiketleme_v2/`, which is not committed:
`greenchoice annotation-pool`

Fill a sheet by clicking in a local page (127.0.0.1 only; each saved review is written back to the
same CSV, a numbered copy is kept when the page starts):
`greenchoice label-tool --sheet data/interim/etiketleme_v2/etiketleme_A.csv`

Label products by hand (decision 37). The first command draws 150 products once (100 per
person, 50 of them shared) and refuses to overwrite them; the second opens the page, which never shows the system's score or label:
`greenchoice product-pool`
`greenchoice label-products --sheet data/interim/urun_etiketleme_v2/urun_etiket_A.csv`

When both people are done, compare the sheets, settle the disagreements in the file it writes
(`decision` column), run it again, then compare the trained models with the current score and get
SHAP values (decision 38; needs the `ml` extra):
`greenchoice collect-product-labels`
`greenchoice train-scorer`

Run the user study (decision 39). The first command picks the product pairs once, after the final
scores, and freezes what the screen shows; the second runs a session (`deneme` = trial):
`greenchoice study-pairs`
`greenchoice study-tool --who A`

The `--eprel` file is a CSV of values read from public EPREL pages (the EPREL public API
needs a key, which arrived on 2026-12-25). Rows were read by hand, except those added by
an AI-assisted browser lookup (decision 40) or from the EPREL public API (decision 41); both say so
in the `note` column. Template:
`data/templates/eprel_manual.csv`; collection guide: `docs/eprel-manual-toplama.md` (Turkish). The file is validated row by row: energy
class must be A-G, the source URL must be an EPREL page, numbers must parse, and duplicate
model codes must agree. The build summary reports `eprel_matched`.

## Tests

```bash
pytest                    # 612 tests
ruff check src tests      # lint
cd frontend && npm test && npm run build
```

Last verified: 2026-12-26, Python 3.13 - 612 passed, `npm ci && npm run build` passes; ruff
reports one older finding (`DTZ001` in `tests/test_sheets.py`); `npm test` passes 33 tests. They
use Node's own test runner and need Node 22.18 or newer (CI does not run them yet).

## Team workflow

Roles and schedule: [docs/gorev-dagilimi.md](docs/gorev-dagilimi.md) (in Turkish).
Current status and the next tasks for Person A: [docs/devir-kisi-a.md](docs/devir-kisi-a.md).
Rules for AI assistants working on this repository: [AGENTS.md](AGENTS.md) (`CLAUDE.md` imports it).
Rules: [CONTRIBUTING.md](CONTRIBUTING.md). One branch per task, pull request, review by the
other person, then merge to `main`.

## Progress and changelog

### 2026-12-26 - The user study as a Google Form (decision 51)

- `greenchoice study-form` writes a Google Apps Script file that builds a short version of the study (4 pairs, 20 answers) as one form in the researcher's own
  account (`src/greenchoice/study_form.py`; needs Chrome or Edge for the product card pictures). `greenchoice
  study-form-import --csv ...` turns the downloaded answers into `sonuclar_F.csv`, which `study-report` reads.

### 2026-12-26 - The combined review method is on the site (decisions 49 and 50)

- Second test, 100 new reviews labelled by both annotators, each method measured once (micro F1): hybrid 0.825, BERTurk 0.780,
  wider rules 0.706, TF-IDF 0.626, first rules 0.429. Labels without review text: `data/annotations/test_v2/`.
- The site database is built with `greenchoice build --source interim --eprel data/raw/eprel_manual.csv --nlp hybrid
  --nlp-model models/berturk_v1`. The model folder is not in Git. Without `--nlp` the first rules are used.
- Durability now weighs 0.10 in both categories, because only 38 of 400 products have durability reviews.
- BERTurk reads reviews of similar length together: faster on a CPU, same labels on a check of 1,000 reviews.
- Scoring models, sensitivity and the assistant (96 of 100) were measured again: `docs/oturum-devri.md`, section A,
  `docs/duyarlilik-analizi.md` and `docs/asistan-olcumu.md`.

### 2026-12-26 - Unknown consumption no longer earns full energy points (Person B)

- A product with a known energy class but unknown annual consumption now gets the median consumption
  score of its class (decision 48). Before, the class score stood alone: 36 class A washing machines
  without consumption data scored 100, against an average of 85 for the 132 with data.
- Effect on the same input data: 47 washing machines lose up to 2.5 points, 58 refrigerators gain up
  to 2.8, 31 relative labels change. Rebuild the database (`greenchoice build`) to apply it.

### 2026-12-26 - The same product in another shop (Person B)

- The product details now list the other shops' listings of the same product, with price, score
  and label, and open them (decision 47). The match is strict: same name apart from case, Turkish
  characters and spacing, and no known fact that disagrees. Listings are not merged; no score
  changes. The API gains `ProductDetail.other_listings` and `ProductDetail.shop`; the panel shows the
  shop of the open listing when there are others.

### 2026-12-26 - Sources for the fridge lifetime and the tariff check (Person B)

- The 12-year refrigerator lifetime now has a source (decision 12): the EU preparatory study
  gives 16 years in total and 12-13 years up to the first replacement. The value is unchanged.
- No national electricity tariff newer than 4 April 2026 was found (decision 15); check again in
  January 2027. Documentation and one config comment only; no result changes.

### 2026-12-26 - Priorities keep the default ranking; assistant cards match the list (Person B)

- Fix: "Re-rank" without changing a choice reordered most products, because the starting choices
  only round the default weights. Unchanged choices now mean the default weights
  (`frontend/src/weightLevels.ts`). A link shared earlier still opens with its own weights.
- Fix: cards in assistant answers showed the default score while the list showed the user's own.
  They now show the list's score, label and strip (`frontend/src/listedProducts.ts`). Which products
  an answer picks, and the text of a free question's answer, still use the default score.

### 2026-12-26 - The open assistant follows the selection (Person B)

- Fix: products ticked while the assistant was open did not reach its answer. It now describes or
  compares the current selection as it changes (`frontend/src/selectionFeed.ts`).
- Fix: the product buttons in the chat read "Compare" / "In comparison" but only added to or removed
  from the selection. They now say "Add to selection" / "Remove from selection".

### 2026-12-26 - The assistant answers about the selected products (Person B)

- With products selected in the list, "Ask the assistant" now starts by comparing them: highest
  score and the criterion behind the lead, lowest price and total cost, and for each product its
  strongest and weakest criterion. One product is described and a second one is asked for.
- Worked out in the browser from the data on screen (`frontend/src/selectionSummary.ts`): no
  request, no Gemini key and no API change. Free questions still do not know the selection.

### 2026-12-26 - Better scenes, category switch and clearer guide (Person B)

- No new package: `git pull` is enough after the previous entry's `npm install`.
- Opening scene: more detailed fridge and washing machine with studio lighting and leaves.
- Changing category now plays a short scene of the chosen appliance (under 2 s; a click or Esc
  skips it). Not for jumps made from the chat, with reduced motion or without WebGL.
- Assistant: the 3D mark was replaced by a drawn leaf with circuit veins, in the welcome view, the
  button, the panel header and while it thinks. It no longer needs three.js.
- "What is GreenChoice?": a small animated picture of price, energy and reviews becoming the score.
- Guide, "Reading results": the scores of the open category by label, with counts and limits, from
  the products on screen. "Data and limits": where the data comes from, how much of it each field
  and criterion has, and the limits grouped by subject.
- First frontend unit tests (`frontend/tests/`, `npm test`).
- Interface only: no API, database or score change.

### 2026-12-26 - Opening scene, assistant and guide animations (Person B)

- New packages: `three` 0.188.0 (MIT) and, for type checking only, `@types/three`. Run
  `npm install` in `frontend/` after pulling. three.js is a separate file (about 143 kB gzipped),
  downloaded only when a scene is shown; the main script grew by about 4 kB.
- A short opening scene (fridge and washing machine) once per browser tab, with a skip button. It
  is not shown with reduced motion, without WebGL or for a shared link.
- Assistant: a small 3D mark on the welcome view, a turning leaf while it answers, two rings on the
  button once. Guide: the criteria weights and an example score strip fill in as small bars.
- Fixed: a shared link could put products of the other category into the comparison; an answer
  still on its way reappeared after the chat was cleared.
- Interface only: no API, database or score change.

### 2026-12-26 - Site and data check

- `/api/products?q=` now matches names typed in capitals or without Turkish letters ("BUZDOLABI",
  "buzdolabi"); the site itself searches in the browser and already did.
- The "How to use" guide names all energy data sources (tr, en, de) and says that without a known
  consumption the energy score comes from the class alone.
- Open: 36 of the 37 washing machines with a full energy score have no known consumption
  (`docs/oturum-devri.md`, section 5H).

### 2026-12-26 - Manufacturer label files by article number (decision 46)

- 13 rows added from 9 official label PDFs of the Arçelik group, found by the article number on the
  listing page. Products with a known consumption go from 267 to 280 of 400, with a known class from
  382 to 385. Code did not change.

### 2026-12-25 - Energy labels from shop listing photos (decision 42)

- 126 rows added to `data/manual/energy_labels.csv`, read from the EU energy label shown in the
  listing's own photos (and copied to listings with the identical model code; the `note` column says
  where each row came from). Products with a known consumption go from 141 to 267 of 400, with a
  known class from 375 to 382. A seller photo is a weaker source than a manufacturer file.
  Code did not change.

### 2026-12-25 - Wider rules and a second test (decision 45)

- `--nlp rule_v1` reads `config/aspects_v1.yaml`; phrases may contain a gap (`servis ... teşekkür`) and an `ignore`
  list. The site still uses the first version.
- `greenchoice new-test-pool` draws 100 new random reviews; `greenchoice extend-train` moves the old test into the
  training part. The Colab notebook only trains now; the test runs once on the computer.

### 2026-12-25 - Final labels and first model results

- Shared decisions are done: review and product labels, agreement and both AHP forms are in `data/annotations/`
  (no review text). Decisions 43 and 44: data used for the scoring models, weights stay.
- Fixed: `eval-nlp` dropped test reviews labelled only with performance, and the `train-nlp` report scored
  performance although it is not learned. Results are in `docs/oturum-devri.md`, section A.

### 2026-12-25 - Shared decisions and study analysis

- `greenchoice decide --sheet ...` opens a page on which both annotators settle the reviews or products they
  labelled differently (`src/greenchoice/decisions.py`). It never shows the system's own score or label.
- `greenchoice eval-nlp --nlp tfidf|berturk --nlp-model ...` measures a trained method exactly like the rules.
- `greenchoice study-report` computes the user study results by the plan in `docs/kullanici-calismasi.md`
  (`src/greenchoice/study_analysis.py`), written before the first session. No score or API change.

### 2026-12-25 - EPREL API lookup (decision 41)

- 8 records added from the EPREL public API, accepted only on exact model code, exact model name,
  barcode, manufacturer product fiche or a trailing production number. 7 of them match a product:
  `eprel_matched` 110 to 117, products with a known consumption 134 to 141 of 400 (65
  refrigerators, 76 washing machines). Code did not change.

### 2026-12-25 - EPREL values for more products (decision 40)

- 62 EPREL records were added by an AI-assisted lookup on the public EPREL website. Products
  with a known consumption went from 72 to 134 of 400 (62 refrigerators, 72 washing machines)
  and `eprel_matched` from 48 to 110. The data file stays outside Git; code did not change.

### 2026-12-24 - Smoother interface

- "What is GreenChoice?" stands beside the list until a product is chosen (`components/Intro.tsx`).
- Side panel, category, guide section and assistant contents fade out before the new ones fade in. The
  comparison, "My tariff" and "My priorities" unfold downwards; the guide and the assistant slide in from
  the right. One speed for all (`src/motion.ts`); no movement when the system asks for reduced motion.
- The filter, sort and language menus are our own (`components/Dropdown.tsx`): they open on hover, click,
  touch or key. A click on the GreenChoice name reloads the page.
- Fixed: the page froze for a moment when the comparison opened (the list of 200 products was drawn
  again). Frontend only: no API, database or score change and no new package.

### 2026-12-23 - The assistant searches more and says what it left out (decision 36)

- New search fields: annual electricity, water per wash, warranty, number of reviews, durability and service
  complaints from reviews. Features such as "no frost" or "1400 devir" are looked for in product names.
- A wish that cannot be applied is named in the reply in the customer's own words. The score and the comparison
  of the two categories are explained by code. The model still only reads the question.
- 95 of 100 new questions right (about 89-98% with 95% confidence). Questions and code were written by the same
  language model, so real users may see a lower rate. Details and limits: `docs/asistan-olcumu.md`.

### 2026-12-23 - How reliable are the labels and the assistant?

- `greenchoice label-rule` (`scoring/label_rule.py`): keeps the 25% groups of decision 26, which were the most
  stable of the sizes tried, and shows a weakness: products with more reviews score higher, because reviews
  almost only praise durability. See `docs/duyarlilik-analizi.md`.
- 40 new assistant questions, written by a language model before looking at the prompt: 26 correct (65%). Most
  failures ask for data we have but the assistant cannot search (`docs/asistan-olcumu.md`).

### 2026-12-23 - Clearer review box

- "What do users say?" has a colour key, the positive share next to each bar ("90% positive") and one dot
  per review below 5 reviews, where a share would not be reliable (`components/compare/TopicOpinion.tsx`).

### 2026-12-23 - Layout for laptops and projectors

- With four products selected, the other boxes are disabled and the bar says why.
- A comparison never mixes categories: adding a product of the other category from an older assistant
  answer moves the page there and starts a new comparison.
- The assistant keeps the keyboard focus after a question, so Esc closes it and the next question can be typed.
- Fixed: the product details had no close button on wide screens. They now have a bar with "Close" that
  stays in sight, and taking the open product out of the comparison closes its details too.
- The parts of the comparison are boxes with one band for the title and its explanation
  (`components/compare/Panel.tsx`); best values and "little data" have a small coloured mark.
- Fixed: at about 1000-1200 px (projectors, zoomed pages) product names were squeezed to one letter per
  line; the list now moves the score strip under the name when it is narrow.
- With products selected, the assistant button sits in the selection bar instead of covering the tables;
  the bar is one line and stays at the bottom also for short lists. The detail panel can be scrolled to its end.

### 2026-12-23 - Detailed comparison (decision 35)

- The comparison has two views: "Summary" (the previous table, unchanged and still the default) and
  "Detailed" with charts: criterion bars with the category average, lifetime cost bars, price against
  score for the whole category, how often reviews mention a topic, and a table of all values with
  "show only what differs". The shared link keeps the view; it prints and works on phones.
- Unknown values stay unknown: no total cost without consumption data, no bar below 5 mentions, and the
  best value is chosen among known values only.
- Interface only: no API, database or score change and no new package (`frontend/src/compareDetails.ts`,
  `priceScore.ts`, `components/compare/`).

### 2026-12-23 - An LLM as a separate annotator (decision 34)

- `collect-labels` also reads `etiketleme_claude.csv`: 150 train reviews labelled by a language model,
  stored under the annotator name `claude`. It refuses such labels for test reviews and for reviews a
  person has labelled. Kappa and P/R/F1 use only the 100 test reviews labelled by both people.

### 2026-12-22 - Score strip and new interface (Person B, decision 33)

- Every product shows its score as a strip of its criteria (`frontend/src/scoreParts.ts`,
  `components/ScoreStrip.tsx`): the filled length is the score, criteria without data are hatched.
- API, additions only: `ProductSummary.points`, `imputed`, `n_reviews`, `total_cost_tl` and
  `Category.lifetime_years`. `/api/products` and `/api/score` accept the user's own tariffs, so the
  total cost in the list equals the one in the detail.
- New header, list, sticky detail panel (full screen on phones), selection bar for comparisons and
  a lifetime cost bar. The assistant is a panel in the same style; its behaviour is unchanged.
- `styles.css` is split into `styles/base.css`, `page.css`, `guide.css` and `chat.css`. The typeface
  (Hanken Grotesk, SIL OFL) is served from `src/assets/fonts/`; no new npm package.
- Follow-up fixes: `/api/score` rejects unknown criteria and negative weights (422); asking the
  assistant about two models compares the best listing of each, also when a model has several;
  products missing from an old shared link are dropped and the rest is still compared.
- 514 tests. The interface was checked in a browser in three languages from 360 to 1366 px.

### 2026-12-21 - Labelling page, new review pool (Person A, decision 32)

- `greenchoice label-tool` (`nlp/label_tool.py`): a page for one annotation sheet. Buttons per
  aspect, every save checked with the `collect-labels` rules and written to the same CSV. Standard
  library server bound to 127.0.0.1; requests with another Host header are refused.
- New aspect `performance` (`config/aspects.yaml`, `label_only`): labelled and counted in kappa
  and the gold file, but not learned, not measured by `eval-nlp` and not in the score.
- `annotation-pool` chooses each review text once, because the same review is copied to the same
  model's listings in other shops. Defaults now read `data/interim/products.csv` and write
  `data/interim/etiketleme_v2/`; `collect-labels` reads that folder.

### 2026-12-19 - `import-reviews` keeps existing reviews; evaluation section (Person A)

- `import-reviews` replaced `reviews.csv`, so reviews from `fetch-reviews` and `add-page-reviews` were
  lost. It now adds unseen reviews, keeps every old row and completes a text that had been saved
  cut off. All three commands back the file up under a new number each time; `fetch-reviews` used to
  replace its previous backup.
- `docs/rapor/evaluation-section.md`: draft of the report's evaluation section with the numbers
  measured so far. Review analysis, agreement with people, SHAP for a trained model and the user
  study are marked as not measured yet.

### 2026-12-19 - Score calculation, own costs, sharing (Person A, decision 31)

- Product detail shows the whole calculation: value x weight = points, summing to the score, and the
  difference from the category average. The score is linear, so these differences are its exact SHAP
  values with the category as background; a trained model would need the `shap` package.
- Own electricity and water price and washes per week recalculate the lifetime cost. The score keeps
  the standard tariff. Standard values are shown with their source (`tariffs` in `categories.yaml`).
- Comparisons can be shared as a link (products, weights and own costs are in the address) and saved
  as PDF through the browser's print window.
- Fixed: with own weights the list was re-ranked, but the detail and the comparison kept the
  standard score.

### 2026-12-19 - Assistant: the model reads, our code answers (Person A, decision 30)

- Free questions: Gemini only turns the question into validated conditions (`chat/intent.py`) and
  never sees a product. Code filters, ranks and counts (`chat/search.py`) and writes the answer in
  tr/en/de (`chat/replies.py`). The old prompt with the product table is gone.
- `eval-chat` has 25 questions instead of 7 and saves how the model read each question.
- Measured on the same data and questions (`gemini-3.5-flash-lite`, 25 x 2): products right 42/50
  before (commit `1582cdb`), 50/50 after; coverage and tie counts 2/8 before, 8/8 after; median
  answer time 1.5 s before, 1.0 s after.
- Limit: one person wrote the questions and the prompt, and some prompt examples resemble the
  questions, so 100% describes this set only. Questions written by someone else are still needed.
- HTTP 402 is now shown as "quota used up" instead of "cannot be reached".

### 2026-12-19 - Reviews from Trendyol product pages (Person A, decision 29)

- New `greenchoice add-page-reviews`: run `crawl-trendyol` first, then this. It reads the up to 20
  text reviews inside each allowed Trendyol product page, and gives products from other shops the
  reviews of the same model on Trendyol. Author names are never kept; the old file is copied first.
- 3,534 new reviews; products with fewer than 5 reviews: 221 -> 93. 442 tests.

### 2026-12-19 - Relative labels, capacity and a wrong energy class (Person A, decisions 26-28)

- Labels are relative to the category: top 25% recommended, bottom 25% not recommended. Products
  with fewer than 5 reviews get no verdict (`low_data` in the API, "Az veri" in the interface).
  Scores do not change. **Decision 26 waits for Person B's approval.**
- Capacity is read from the product title first. Store ranges such as "11 - 13 L" were read as 11.
  Known capacity: refrigerators 20 -> 140, washing machines 136 -> 199 (of 200 each).
- The top refrigerator (Altus ALK 471 XE) was class A only in the store listing; the manufacturer
  says E, 295 kWh/year. It moves from rank 1 to 11.
- 436 tests.

### 2026-12-19 - Assistant evaluation result (Person B, decision 25)

- Fourth `eval-chat` run after the fixes (`gemini-3.5-flash-lite`, 7 questions x 3): products right
  21/21, coverage 6/9, no errors or cut-off answers. The three coverage misses all leave out how
  many products tie on the lowest noise. Runs: 5/7, 17/21, 17/21 (a reverted change), 21/21.
- `docs/oturum-devri.md` (Turkish) is rewritten for the next session: results, open PR, next tasks.

### 2026-12-19 - Cut-off answers and tie counts (Person B, decision 25)

- Second evaluation after the order fix: products right 17/21 (81%), coverage 6/9. Three answers
  stopped mid-JSON at the output limit (thinking tokens count against it), which the site would
  have shown as raw text: a reply with `finishReason` `MAX_TOKENS` is now a `truncated` error
  (HTTP 502, clear message) and the limit is 4096 tokens.
- The lifetime-cost check now follows the approved design (the first product must be the lowest).
- A line with each numeric column's lowest and highest value and its tie count was tried for the
  model's miscounted ties and removed after a third run: ties did not improve, and wrong answers
  picked exactly the highest scores it listed. Third run: products 17/21, coverage 3/9, no cut-off
  answers. Details in decision 25.

### 2026-12-19 - First assistant evaluation and table-order fix (Person B, decision 25)

- First real `eval-chat` run (`gemini-3.5-flash-lite`, one run per question): products right 5/7,
  coverage 2/3. Root cause of the two wrong answers: the match that puts products named in the
  question first also counted descriptive words such as "çamaşır makinesi" or "sınıfı", so the
  table lost its score order. Now only brands and model codes count; the rules state the order,
  keep named brands, and no longer give an English example the model copied into Turkish replies.
- Also fixed while running it: `eval-chat` printed nothing until the end, and its JSON report
  failed on a numpy bool after all questions were asked.

### 2026-12-19 - Assistant evaluation command (Person B, decision 25)

- `greenchoice eval-chat` asks the assistant the seven questions that were checked by hand on
  19.12 and grades every answer against the database: are the products right, and does the reply
  state the coverage and tie counts. It asks exactly as the API does, respects the per-minute
  limit and reads `GEMINI_*` from `.env` without printing the key. It prints one line per answer
  as it goes (a full run takes minutes). Offline tests use a fake model.
  `chat_settings` can now read a given mapping; `python-dotenv` (already installed through
  `uvicorn[standard]`) is listed as a direct dependency.

### 2026-12-19 - Assistant states its coverage (Person B, decision 25)

- Above the product table the model now gets a coverage line counted by code: for each column, how
  many products have a value (noise is known for only 20 of 200 refrigerators). When an answer
  depends on such a column the assistant says for how many products we have it; it says how many
  products tie on the deciding value, and answers an off-topic question politely with an example
  question. The API builds the prompt through one function, `answer.prompt_for`.

### 2026-12-19 - Session hand-over (Person B)

- `docs/oturum-devri.md` (Turkish) records what this session did, the local data that is not in
  Git, and the next tasks in priority order. `AGENTS.md` now points every assistant to it first.

### 2026-12-19 - Guide redesign (Person B)

- The "How to use" guide follows the team's Stitch mockup: icon tabs, step and criterion cards, a
  footer that leads to the next section. Texts and weights are unchanged; the mockup's own sample
  texts were not used where they did not match the project.

### 2026-12-19 - Shopping assistant (Person B, decision 25)

- A chat window answers quick actions (high energy score, best rated, value for money, compare two,
  under 15,000 TL, class A, 4.8+ rating) from our own data with fixed rules, with no API key.
- Free questions go to Google Gemini with the whole category as a table; the model may only answer
  from it, ids not in the table are dropped. Default model `gemini-3.5-flash-lite` (1-2 s in a
  19.12 measurement; `gemini-3.8-flash` took 60-70 s). The badge shows "online" only after Google
  accepts the key. Seven test questions checked by hand against the database were all right.
- Fixed on the way: the product list showed only the first 100 products (API default limit), the
  page overflowed sideways on phones, and the chat covered the product it opened. 378 tests.

### 2026-12-17 - n11 as a second shop (Person B, decision 24)

- Target is about 200 products per category. Trendyol alone fell 89 short even at 10 ratings, so
  `collect/n11.py` reads n11's category pages (`crawl-n11`) and product pages (rating, marked
  energy class, three reviews). `select-candidates`, `add-candidates` and `fetch-reviews` now handle
  both shops; one model listed in both shops stays one product.
- Found while wiring it up and fixed with tests first: the pilot loader rejected `n11-` ids (prefix
  had to be letters only), and n11 attributes are `key`/`value`, not `name`/`value`. 325 tests.

### 2026-12-17 - Photo reviews for the new products (Person B, decision 23)

- The 112 new products had no reviews, and the scorer filled their review criteria with the
  category median: all 63 new washing machines came out "Önerilir". Trendyol's review service is
  still disallowed (apigw robots.txt, checked again), but the review page itself is allowed and its
  HTML carries the reviews that have photos.
- `collect/trendyol_reviews.py` and `greenchoice fetch-reviews` read them: one row per review (a
  review with three photos appears three times on the page), no names, `review_source = photo`.
  Checked against a real page: 30 photo entries were 20 reviews. 297 tests.
- Photo reviews are a selected sample; the report must count them apart from saved-page reviews.

### 2026-12-17 - Chosen candidates join the product list (Person B, decision 22)

- `greenchoice add-candidates` turns the products `select-candidates` chose into rows of a new
  product list (`collect/additions.py`). Model codes come from the title when it names exactly one;
  `model_code_source` (new optional column, `docs/data-contracts.md`) tells `manual` from `title`.
- First real run (2026-12-17): 1,214 candidates from 82 category pages; selection with target 100
  and brand cap 25 chose 60 washing machines and 52 refrigerators (8 short: 20 compact fridges are
  excluded and too few others have 30 ratings), so the list grows from 80 to 192 products.
- Fixed: `select-candidates` crashed with `KeyError` when the pool had no candidate for one
  category (e.g. after crawling one category). Regression test added. 279 tests.

### 2026-12-17 - Candidate products from Trendyol category pages (Person B, decision 21)

- The advisor asked for many more products. Hepsiburada still blocks automated requests, but
  Trendyol's robots.txt (read 2026-12-17) allows plain category pages and their `?pi=` pages.
  Search, sorting, filters and the review API stay off limits and are never requested.
- `collect/trendyol_listing.py` reads the product JSON the page HTML carries (36 products per page)
  and `greenchoice crawl-trendyol` reads every page of both categories through `PoliteClient`. On
  2026-12-17 that was 1,553 refrigerator and 1,341 washing machine listings. Accessories, dryers,
  bundles and other shop categories are dropped and counted; the title rule moved to
  `collect/appliances.py` and is shared with `import-listings`.
- Energy class is taken only on the 2021 scale ("E (Yeni Enerji Sınıfı)", or a bare letter next
  to "A'dan G'ye"); a class that contradicts the title is dropped. Both cases were found on real
  pages and are now tests.
- Verified on a real page sample in a browser (not committed); tests use synthetic pages and the
  real `PoliteClient` over a fake session (robots.txt obeyed, cache reused). 267 tests.
- Not automated: reviews and EPREL. New products get median-filled review criteria until their
  reviews are saved by hand. The change to decision 17(b) needs Person A's approval.

### 2026-11-24 - Best values in the comparison and energy class badges (Person B)

- The comparison table marks the best cell of every row in green (lowest price, total cost and
  kWh, best energy class, highest score and criterion scores) and gains an energy class row.
  Missing values and values filled with the category median never win, ties all win, and a row
  where all real values are equal has no winner (`frontend/src/compareBest.ts`). A legend under
  the table says this in the chosen language; screen readers hear "best" in the cell.
- Energy classes are shown as coloured arrows after the EU label's A (dark green) to G (red)
  scale (`components/EnergyBadge.tsx`). The colours approximate that scale and are not the
  official print values; text contrast is at least 4.5:1. Values outside A-G get a grey badge.
- Frontend only; checked in a headless browser in all three languages.

### 2026-11-24 - Shop link and model code in the product details (Person B)

- The detail panel shows the model code (when known) and a "Mağazada gör" link to the product's
  shop page, opened in a new tab (`rel="noopener noreferrer"`). Both fields already came from
  the API (`ProductDetail.url`, `model_code`); only `http(s)` addresses become links. Texts in all
  three languages. Frontend only; checked in a headless browser.

### 2026-11-24 - Interface languages: Turkish, English, German (Person B, approved by Person A)

- A language menu in the header (globe icon, language names in their own language: Türkçe ·
  English · Deutsch; no flags, because a flag names a country, not a language). The choice is
  remembered in the browser and sets `<html lang>`. Turkish stays the default.
- Every API endpoint takes an optional `?lang=tr|en|de` for category and criterion names, the
  label text and the explanation sentences (`docs/api.md`). Without it the response is the
  original Turkish one, unchanged. Explanations are still stored in Turkish; for another
  language the API re-renders them from the stored criterion, direction and impact and the real
  values in the same product row (`explain/locales.py`, `explain/templates.py::localize_explanations`).
  New `greenchoice/i18n.py`; English and German names in `config/categories.yaml` (`names`).
- Frontend texts live in `frontend/src/i18n/` (`tr.ts`, `en.ts`, `de.ts`). The other languages
  are typed against the Turkish one, so a missing text fails `tsc`. Numbers follow the
  language's format; prices stay in TL and product names stay as in the shop (no invented
  data: no currency conversion, no translated titles). Switching language keeps the selected
  category, filters, comparison and custom weights; only names and sentences are refetched.
- Verified: the sample build's `scores` table is identical before and after the change
  (Turkish output unchanged); 224 tests pass (new `tests/test_i18n.py`; new API tests in
  `tests/test_api.py` need FastAPI and run in CI); all three languages checked in a headless
  browser against responses from the real API handlers. The German texts still need a check by
  a native speaker (decision 20). `npm run build` with the pinned toolchain still has to run.

### 2026-11-24 - In-app user guide (Person B)

- A "Nasıl kullanılır?" button in the header opens a side panel with four tabs: getting started
  (what the tool is, step-by-step use), criteria (what each of the six criteria measures, its
  data source, what earns a high score, and the current category's default weights from the
  API), reading the results (score and label thresholds, "compared with similar products",
  the +/- impact numbers, "(veri yok)" imputation, lifetime cost) and data limits. The empty
  detail panel links straight to the results tab.
- The texts describe what the pipeline does today (`scoring/criteria.py`, `preprocess/tco.py`,
  `explain/templates.py`). The label limits (since 2026-12-19: 25% shares, 5 reviews) are repeated in
  `components/guide/sections.tsx` and must stay equal to `config/categories.yaml`.
- Accessible dialog: Esc, the close button or a backdrop click closes it, focus moves in and
  back, tabs use ARIA roles, the animation respects reduced motion. Frontend only.
- Checked in a headless browser on desktop and mobile widths (bundled with esbuild against
  JSON from the real API handlers); `npm run build` with the pinned toolchain still has to run.

### 2026-11-24 - Search, filter and sort in the product list (Person B)

- A toolbar above the product list: free-text search on name and brand (case-insensitive,
  Turkish letters folded, so "camasir" finds "Çamaşır" and "SIEMENS" finds "Siemens"; every
  word must match), filters for energy class and recommendation label, and sorting by score,
  price (up or down) or energy class (A to G). It shows "shown / total" and a reset link.
- Filter options are built from the loaded products, so the UI never offers an empty choice.
  Missing prices or energy classes always sort last. Values outside the 2021 A-G scale (the
  synthetic sample still has one "A++") are not ranked against it and sort with the unknowns.
- Filtering runs in the browser on what `/api/products` or `/api/score` returned, so it also
  works after re-ranking with custom weights. Switching category resets the filters.
  Frontend only (`frontend/src/listView.ts`, `components/ListToolbar.tsx`); the API and the
  contracts are unchanged.
- Verified without the pinned toolchain (no package network in that environment): strict
  `tsc` on `listView.ts`, 20 assertions on the pure filter/sort functions, and a headless
  browser run of the bundled UI against JSON produced by the real API handlers on the sample
  database. `npm run build` with the pinned versions still has to run before merging.

### 2026-11-10 - Importance choices instead of weight sliders (Person A for Person B)

- The weight panel now asks, for each criterion, "Önemli değil / Önemli / Çok önemli" (relative
  weights 0 / 1 / 2; the API scales them to sum to 1). Starting choices follow the category's
  default weights (0.20 and above is "very important"). With every criterion set to "not
  important" the re-rank button is disabled. Frontend only; the API is unchanged.

### 2026-11-10 - Energy data for products outside EPREL (Person A)

- 32 of 80 products had no energy class. The official EU energy labels of 23 of them were read
  by hand from the manufacturers' Turkish sites and stored with their URLs in
  `data/manual/energy_labels.csv`; 7 more get the class from the store title ("E Enerji Sınıfı").
  Pre-2021 classes (A+++ ...) are never used. 2 products remain unknown.
- New `preprocess/energy_labels.py`; `build` fills only empty fields in the order EPREL, label,
  shop data, title, and writes the source to `energy_source`. Method and doubts:
  `docs/enerji-etiketleri.md`. Energy class known for 78 products (was 48), annual kWh for 71
  (was 48). 161 tests.

### 2026-11-07 - User study design draft (Person A, task A4.1)

- `docs/kullanici-calismasi.md` (Turkish): within-subjects study with 10–15 participants, score-only
  versus explained product cards, counterbalanced order and product sets, an objective
  comprehension question per task, seven Likert items written for this study, Wilcoxon signed-rank
  with Holm correction, draft consent text and questions for the advisor (ethics approval, analysis).
- Product pairs are chosen after the scoring decisions (B3). No personal data is collected.

### 2026-11-07 - NLP background reading and BERTurk notebook (Person A, task A0.2)

- `docs/literatur.md`: 20 sources (19 papers + the BERTurk release) in five themes: review
  mining and ABSA, transformers and Turkish, explainability, multi-criteria scoring, energy
  efficiency and consumer choice. Each citation was checked against its publisher page and each
  note says what was read (full text, abstract or metadata) and where an open PDF is.
- `notebooks/02_A_berturk_denemesi.ipynb` for Colab: tokenizer, sentence vectors and a 9-label
  multi-label head with a short training run on invented sentences. Ran without errors in
  Colab on 2026-11-07; the loss fell from 0.560 to 0.235 in 30 steps (setup check only).

### 2026-11-07 - Exploratory data analysis (Person A for Person B, task B1.4)

- `notebooks/01_B_eda.ipynb` reads the database built from the real data and saves four figures
  to `docs/figures/` (price, energy class, star ratings, rule-based aspect mentions). Outputs are
  counts and shares only; no review text.
- Main numbers: energy class missing for 50% of refrigerators and 30% of washing machines, no
  warranty data, 86.5% of reviews are 5 stars, the 3 most reviewed products hold 28% of reviews.
- `matplotlib` added to the `dev` extra.

### 2026-11-07 - First end-to-end run on real data (Person A for Person B, task B1.3)

- `greenchoice build` ran on the 80 products, EPREL records and 3,467 collected reviews; the
  API serves the real products. No code changed. Steps and findings: `docs/gercek-veri-ilk-calisma.md`.
- Findings for the scoring work (B3): the label depends mostly on the category (37/40 washing
  machines but 10/40 refrigerators are "recommended"). Most of the 15-point gap comes from the
  service criterion, which is nearly constant (0.98) but weighted 0.20 for washing machines and
  0.10 for refrigerators; energy class adds only 2.3 points. Products without an energy class score
  higher because the median fills the gap. No product is "not recommended". Options were tried on
  the same data and are listed; nothing was changed before Person B decides.

### 2026-11-07 - Sensitivity analysis (Person A for Person B, task B3.3)

- `scoring/sensitivity.py` and `greenchoice sensitivity`: electricity price (-50%, +50%, upper
  tier), lifetime (8, 15 years) and each criterion weight (+/-50%, equal weights) are changed one
  at a time; the ranking inside each category is compared with Kendall tau, top-10 overlap and
  label changes. Results and limits: `docs/duyarlilik-analizi.md`.
- On the real data the ranking hardly moves with electricity price or lifetime (tau >= 0.98) but
  does move with weights; labels are fragile near the 70 threshold. For the cheap-but-inefficient
  question, the median break-even electricity price is 49 TL/kWh (refrigerators) and 104 TL/kWh
  (washing machines), against 2.919 today: the efficient model rarely pays back its higher price.
  164 tests.

### 2026-11-07 - AHP criterion weights (Person A for Person B, task B3.1)

- `scoring/ahp.py` and `greenchoice ahp`: each person fills a copy of
  `data/templates/ahp_karsilastirma.yaml` (Saaty 1-9 scale, fractions for the reverse direction)
  in `data/annotations/ahp/`. The command gives weights (principal eigenvector) and the
  consistency ratio per category, per person and combined (element-wise geometric mean).
  Missing, repeated or out-of-range judgements fail with the file and pair named.
- The weights are a suggestion; `config/categories.yaml` is not changed. 161 tests.

### 2026-11-07 - Learned aspect extractors ready for labels (Person A; B2.1 for Person B, A2.1)

- `nlp/tfidf.py`: TF-IDF (character n-grams within words) + one balanced Logistic Regression per
  `aspect:polarity` label. `greenchoice train-nlp` trains on `train`, tunes a threshold per label
  on `val` and reports P/R/F1 on `test` only (`models/tfidf_lr_v0.json`). Labels without a
  training example are listed, not guessed.
- `nlp/transformer.py`: `TransformerExtractor` loads a BERTurk model fine-tuned in Colab
  (`notebooks/03_A_berturk_egitim.ipynb`, class-weighted loss, epoch and thresholds chosen on
  `val`). `greenchoice export-nlp-data` writes the split files the notebook needs; they hold
  review text and stay in `data/interim`. The notebook has not been run yet (no labels).
- `greenchoice build --nlp rule|tfidf|berturk --nlp-model <path>` picks the extractor. 191 tests;
  the BERTurk class is not covered by tests because torch is not installed locally.

### 2026-11-07 - Label collection, kappa and gold file (Person A, task O2.1 tools)

- New `greenchoice collect-labels` (`nlp/labels.py`): reads the filled sheets, checks every value
  (row number in the error), computes Cohen's kappa per aspect on the shared test reviews, writes
  the disagreements to `data/interim/etiketleme/uzlasma.csv` for a decision and builds the gold
  file. 20% of train becomes `val` for threshold tuning. Undecided test reviews stay out.
- **Contract change, needs Person B's approval:** `data/annotations/reviews_gold.csv` no longer has
  a `text` column (review text is never committed); it now has `split`. `eval-nlp` joins the text
  from `data/interim/reviews.csv`, cleans it like `build` and scores the `test` split by default.
- Sheets have a `checked` column, so an empty row can mean "no aspect". Sheets were regenerated;
  the 400 chosen reviews did not change. 184 tests.
- Guideline: counts and proposals for the two open questions (durability at least 6 months; add a
  `performance` label that does not enter the score yet).

### 2026-11-06 - 80-product list handed to review collection (Person A)

- `data/interim/pilot_products.csv` now holds the 80 products of Person B's
  `veri_toplama_v4.xlsx` (40 washing machines, 40 refrigerators), produced with
  `import-sheets` and `check-pilot --out`. The workbook was only read, not changed.
- All 26 earlier products are kept; 54 are new (47 Hepsiburada, 7 Trendyol). Reviews for
  the new products still have to be saved by hand (`docs/yorum-toplama.md`).
- Hepsiburada shows the reviews of a seller listing (`-p-` address) under the product's main
  `-pm-` number. Optional column `review_page_id` in `pilot_products.csv` maps that number to the
  listed product, so ids stay the same as in the workbook and EPREL data. 151 tests.

### 2026-11-05 - Annotation pool (Person A, task O1.1)

- New `greenchoice annotation-pool` (`nlp/pool.py`): 100 random test reviews that both people
  label, and 300 train reviews enriched with keyword candidates (energy, failure, noise,
  service), reviews rated 3 or lower, then random reviews alternating between categories. At
  most 30 train reviews per product. Fixed seed; it refuses to overwrite an existing pool.
- Each annotator gets one sheet of 250 reviews (shared 100 + own 150) in random order, without
  the split, the reason or the rating.
- Dry run on the 1,460 pilot reviews: the rule extractor finds few candidates (energy 1,
  service 6, failure 14), so 180 of the 300 train reviews are random. To be run again on the
  80-product reviews before labelling starts. 176 tests.

### 2026-11-05 - Clear error for a broken Trendyol review card (Person A)

- `import-reviews` crashed with `AttributeError` when a saved Trendyol review card had no star bar
  or no width in it (reported by Person B). It now stops with a `ValueError` that names the file
  and the review id, like the other parse errors.
- 2 new tests; 152 in total. The 1,492 pilot reviews still import unchanged.



### 2026-11-02 - 80-product list assembled (Person B)

- Applied the selection rule to 15 saved Hepsiburada pages and 17 Trendyol product pages,
  looked the chosen models up in EPREL and added 54 products and 18 EPREL records to
  `data/raw/veri_toplama_v4.xlsx`: 40 washing machines and 40 refrigerators.
- EPREL match rate: **48 of 80 (60%)**, below the 70% target of task B1.2. 17 products carry no
  model code in their title (mostly Arcelik, Beko, Grundig, Altus, Vestel) and 15 have a code
  EPREL does not know (mostly Samsung refrigerators, Profilo, LG). Washing machines match much
  better than refrigerators. This is reported as a finding, not tuned away (decision 18).
- `model_code` is now optional in the pilot list (empty means "not in the title"); the report
  counts `no_model_code` separately from codes missing in EPREL. Workbooks made from an older
  template (previous hint text) are still accepted. 150 tests.

### 2026-11-02 - Product selection rule (Person B, decision 18)

- `collect/selection.py` and `greenchoice select-candidates`: pick the products that bring each
  category to 40 from the saved-page candidates and the Trendyol pages. Rank by rating count
  (at least 30), one entry per model (market-suffix variants and codeless titles with the same
  words count as one model), at most 12 per brand, models already held skipped, compact
  fridges (mini, office, under-counter, hotel) excluded. EPREL availability plays no part.
- Real data again found problems that are now tests: "İkili Soğutma", "20+ Program" and "A+++"
  were read as bundle marks and dropped real appliances; a merchant-style product number
  (`pm-mtsam...`) was rejected. 149 tests.

### 2026-11-02 - Candidate products from saved Hepsiburada search pages (Person B)

- `collect/listing_pages.py` and `greenchoice import-listings`: read search pages saved in a
  browser (no network) and write `data/interim/aday_urunler.csv` with title, URL, price, rating,
  rating count and suggested model codes. Advertisement cards, bundles, accessories and other
  appliances are skipped and counted; a page that parses to nothing fails with its file name.
- Checked on 9 real saved pages. Real data exposed three bugs, now covered by tests: prices
  without decimals (`47.930`) were read as 47.93 TL, a "3-piece appliance package" counted as a
  washing machine, and a 1.6k TL accessory counted as an appliance.
- Shared helper `collect/model_codes.py` (also used by the Trendyol reader). 127 tests.

### 2026-11-02 - Polite data collection (Person B, decision 17)

- Tried one honest-User-Agent request per shop: Hepsiburada answers 403 with a CAPTCHA page
  (no scraper, nothing is circumvented), Trendyol serves product pages. Decision 17 records
  the collection method: saved pages for Hepsiburada, a polite reader for known Trendyol
  product pages, product selection by review count rather than by EPREL availability.
- `collect/robots.py`: robots.txt parser with `*` and `$` support (`urllib.robotparser` ignores
  them, so Trendyol's `Disallow: /*?q=` would have been missed). An unreadable robots.txt (403,
  429, 5xx, network error) closes the site. `PoliteClient` now uses it and accepts an injected
  session, so it is tested without network (`tests/test_robots.py`, `tests/test_http.py`).
- `collect/trendyol_product.py` + `TrendyolSource.fetch_product` + `greenchoice fetch-trendyol`:
  reads price, rating and counts, capacity and warranty from the page's schema.org product
  data. Reviews and authors are never returned; the model code is only suggested. Checked on
  the five known Trendyol products. Search, listing and reviews stay unavailable (robots.txt).
- `requests` and `beautifulsoup4` added to the `dev` extra. 29 new tests.
- Fixed `docs/decisions.md`, where a previous edit had removed the "Açık sorular" heading.

### 2026-11-01 - Annotation guideline and energy decision (Person A, task A1.3)

- `docs/annotation-guideline.md` tried on 32 real reviews chosen to be difficult: aspect scopes,
  a table of confusing cases (examples are invented) and a pool plan with a random test set.
- Decision 16: the energy criterion is not fed from reviews. Scoring already used only the energy
  class and kWh, so no scoring code changed; a new test guards it. 104 tests.

### 2026-11-01 - Review cleaning (Person A, task A1.2)

- `normalize_text` shortens elongated letters and removes emoji. No language filter: non-Turkish
  reviews did not appear in the pilot data (samples were Turkish typed without diacritics).
- New `preprocess/scope.py`: "sorunsuz" and "sağlam" next to delivery or installation words no
  longer count as durability. New columns `text_product` and `mentions_logistics`; the raw text
  is unchanged and the extractor reads `text_product`.
- On 1,460 pilot reviews `durability:pos` fell from 218 to 41, other aspects unchanged. Removing
  whole clauses was tried first and dropped: it lost real product mentions.
- 17 new tests; 103 in total. Accuracy is not measured yet, labelled data comes next.

### 2026-11-01 - Review source check and saved-page import (Person A, tasks A0.1, A1.1)

- Source check: Trendyol reviews load from `apigw.trendyol.com`, whose robots.txt disallows
  everything; Hepsiburada answers automated requests with 403. No scraper was written.
- New `greenchoice import-reviews` parses pages saved by hand in a browser (`collect/saved_pages.py`).
  No network access, no usernames. Unreadable pages fail with the file name; the report lists
  missing reviews or pages, and truncated text.
- Checked on real pages: 87 reviews from 2 products. All 9 Hepsiburada reviews with text in the
  page's JSON-LD match on text, rating and date. Trendyol has no such check: ratings come from
  the star bar width.
- 8 new tests with synthetic HTML (no user content in the repository); 86 in total.

### 2026-11-01 - Electricity price from the official EPDK table (Person B, task B0.3)

- `electricity_price_tl_per_kwh` is now 2.919 TL/kWh (placeholder was 3.0): EPDK decision 14461,
  table valid from 2026-04-04, residential low-voltage single-time, up to 8 kWh/day, excluding
  taxes (energy 49.4065 + distribution 242.49 kr/kWh). The high tier (above 8 kWh/day) is
  4.321 TL/kWh. Sources and the open questions (is there a newer quarterly decision, which
  tier a typical household is in) are in `docs/decisions.md` 15 and `docs/kaynak-inceleme.md`.
- Config change only; 78 tests still pass.

### 2026-10-30 - Pilot product list in the repository (Person B)

- `data/interim/pilot_products.csv` (26 products: id, public shop URL, category) is now
  committed through a `.gitignore` exception so Person A gets it with the branch. Everything
  else under `data/interim/` stays untracked.

### 2026-10-30 - Review of the filled workbook (Person B)

- Checked all 12 refrigerator rows against their Hepsiburada pages (price, rating, review
  count) and the washing machines already checked before. Most values matched exactly.
- Found input errors the loader did not catch and fixed the loader: a price typed as `42.218`
  (thousands separator read as a decimal, i.e. 42 TL) is now rejected (price must be at least
  1000 TL), a rating of 0 for "no reviews yet" is rejected (ratings are 1-5, leave empty), and
  `check-pilot` prints the row error instead of a traceback.
- 78 tests (up from 74).

### 2026-10-30 - Excel shows #### (Person B)

- Cause: dates written by the merge script carried a time part (`yyyy-mm-dd h:mm:ss`, 19
  characters) in a 12-character column, and the price column was narrow.
- The template now pre-formats all data rows (dates `yyyy-mm-dd`, prices `#,##0.00`) and uses
  wider date, price, rating and count columns. `collect.sheets.format_sheet` applies the
  same widths and formats to an existing, filled workbook and strips time parts from dates.
- 2 new tests; 74 in total.

### 2026-10-30 - Hand-over report and AI rules (Person B)

- Added `AGENTS.md` (operating rules and project rules for AI assistants; `CLAUDE.md` imports
  it) and `docs/devir-kisi-a.md` (what is done, the input data, ordered tasks and deadlines
  for Person A, and a prompt pattern). Documentation only; no code changed.

### 2026-10-30 - Cost assumptions with sources (Person B, task B0.3)

- Water price set to the official Istanbul (ISKI) 2026 residential tariff, 65.52 TL/m3
  (water + wastewater, excl. VAT), replacing the placeholder 40.
- Washing machine lifetime 10 -> 12 years (sourced); refrigerator lifetime stays 12 years and
  is documented as unsourced. The 220 washes per year assumption was verified in Regulation
  (EU) 2019/2023 Annex V.
- The electricity price could not be verified from an official EPDK table (secondary sources
  disagree), so the 3.0 TL/kWh placeholder stays and is marked as an open question.
- Added `tests/test_config.py` (weights sum to 1, positive assumptions, ordered thresholds).
- `docs/kaynak-inceleme.md` now records the verified EPREL search behaviour, field labels and the
  per-brand match results; `docs/meetings/2026-10-31.md` holds the advisor meeting agenda.
- 72 tests (up from 67).

### 2026-10-30 - First real data review and hardening (Person B)

- Reviewed the first 5 hand-collected washing machines against their EPREL pages: all
  EPREL values (kWh per 100 cycles, water, noise, energy class A) matched. One site value
  (capacity) was wrong and several cells held text instead of numbers.
- Found and fixed silent data loss: `import-sheets` skipped a product typed into the hint
  row (now an error), and the pilot loader turned text such as "4 nokta 6" or "10 kg" into an
  empty value (now rejected with the row number; decimal commas are accepted; ranges checked).
- Fixed `clean_reviews` crashing on an empty review table, so the pipeline runs before any
  review has been collected. Smoke test on 5 real products: 5/5 EPREL matches, scores built.
- 67 tests (up from 55).

### 2026-10-30 - Excel workbook for hand-collected data (Person B)

- Hand-filling the two CSV files was hard to read (and Turkish-locale Excel opens
  comma-separated CSV as a single column), so data entry now happens in one workbook.
- `collect/sheets.py` and `collect/sheets_layout.py`: generate `veri_toplama.xlsx` (Turkish
  headers, hints, dropdowns, frozen header rows) and export its two sheets to the CSVs the
  existing loaders expect. The loaders are unchanged and still validate everything.
- New commands: `greenchoice make-sheets` and `greenchoice import-sheets` (the latter also
  runs the loaders and points to the Excel row of any error). 6 new tests, 55 in total.
- `openpyxl` added to the `dev` and new `sheets` extras. Guide: `docs/veri-toplama-excel.md`.

### 2026-10-29 - Pilot product list (Person B, task B0.2)

- Added `collect/pilot.py`: loader and validator for the hand-built pilot product list
  (required fields, `ty-123456` style ids, known categories, https URLs, unique ids and
  URLs) plus a report with products per category and EPREL coverage.
- New command `greenchoice check-pilot` prints the report and, with `--out`, writes the
  `product_id, url, category` hand-off file for Person A (10 new tests).
- Added the CSV template and `docs/pilot-urun-listesi.md` (Turkish guide).

### 2026-10-29 - Hand-collected EPREL data (Person B)

- Decision: collect EPREL values by hand from public product pages instead of waiting for an
  API key. The terms document has not been read by the team yet; see the guide.
- Added `collect/eprel_manual.py`: strict loader for the hand-collected CSV (13 new tests).
- `greenchoice build --eprel` now uses the loader and reports `eprel_matched`.
- Fixed `merge_eprel` raising `KeyError` when the product table lacks an EPREL column.
- Added the CSV template and the collection guide.

### 2026-10-29 - Environment and EPREL access review (Person B)

- Installed Python 3.12, Node.js LTS and Git; created `.venv`; baseline verified (see Tests).
- Initialised the Git repository with the imported skeleton as the first commit.
- Reviewed how to access EPREL (task B0.1). Result in `docs/kaynak-inceleme.md`:
  - The EPREL public API **requires an API key**.
  - The key requires a declaration sealed with an electronic seal or digital signature.
  - The official API documentation and JSON field names could not be obtained, so
    `FIELD_MAP` in `collect/eprel.py` is still unverified and unchanged.
- Rewrote this README in English.

### 2026-10-22 - Skeleton (imported)

- Repository layout, CI, TCO, SQLite schema, data contracts.
- Review cleaning, rule-based aspect extraction, per-product aggregation, P/R/F1 script.
- Weighted baseline scoring and explanation templates.
- FastAPI with 7 endpoints and a React UI (list, detail, compare, weight sliders).

### Next

- Read the EPREL terms document, then collect 5 refrigerator and 5 washing machine models
  by hand and confirm the washing machine field labels (task B0.1).
- Product listing: pilot list of 10 products per category due 2026-10-31 (task B0.2).
