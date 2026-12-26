"""GreenChoice API.

Çalıştırma:  uvicorn greenchoice.api.main:app --reload
Dokümantasyon: http://localhost:8000/docs
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Annotated, get_args

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from greenchoice import db
from greenchoice.chat import answer, quick
from greenchoice.chat.llm import GeminiClient, LlmError, LlmHealth, RateLimiter, TextGenerator
from greenchoice.config import (
    ChatSettings,
    aspects_config,
    categories_config,
    chat_settings,
    db_path,
)
from greenchoice.explain.templates import build_explanations, localize_explanations
from greenchoice.i18n import DEFAULT_LANGUAGE, display_name, label_text
from greenchoice.listings import other_listing_ids, shop_name
from greenchoice.preprocess.tco import WEEKS_PER_YEAR, lifetime_cost
from greenchoice.preprocess.text import search_key
from greenchoice.schemas import (
    AspectCount,
    Category,
    ChatRequest,
    ChatResponse,
    ChatStatus,
    CostBreakdown,
    CostOptions,
    Criterion,
    CriterionPoints,
    CustomScoreRequest,
    Explanation,
    Language,
    OfflineReason,
    OtherListing,
    ProductDetail,
    ProductSummary,
    ReviewStats,
    Tariff,
)
from greenchoice.scoring.service import score_products
from greenchoice.scoring.weighted import WeightedScorer, is_low_data

SPEC_FIELDS = ["capacity", "noise_db", "warranty_years", "energy_kwh_per_year",
               "energy_kwh_per_100_cycles", "water_l_per_cycle", "energy_class_raw"]


def _clean(v):
    """NaN / pd.NA / numpy türlerini JSON'a uygun Python değerlerine çevirir."""
    if v is None or v is pd.NA:
        return None
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


class Store:
    """Veritabanı tablolarını ilk istekte belleğe alır (prototip ölçeği için yeterli)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.features: pd.DataFrame | None = None
        self.scores: pd.DataFrame | None = None

    def ensure_loaded(self) -> None:
        if self.features is not None:
            return
        if not self.path.exists():
            raise HTTPException(503, f"Veritabanı bulunamadı ({self.path}). "
                                     "Önce `greenchoice build` çalıştırın.")
        self.features = db.read_table("product_features", self.path)
        self.scores = db.read_table("scores", self.path).set_index("product_id")

    def row(self, product_id: str) -> dict:
        self.ensure_loaded()
        match = self.features[self.features["product_id"] == product_id]
        if match.empty:
            raise HTTPException(404, f"Ürün bulunamadı: {product_id}")
        return {k: _clean(v) for k, v in match.iloc[0].to_dict().items()}


# Every endpoint takes an optional ?lang=tr|en|de (names, labels, explanation texts).
# Without it the responses are the original Turkish ones.
LANG = DEFAULT_LANGUAGE


class OwnCosts:
    """The user's own tariffs and weekly washes, as optional query parameters.

    They change only the lifetime cost shown, never the score, because products are ranked under
    the same standard conditions (decision 31).
    """

    def __init__(
        self,
        electricity_price: Annotated[float | None, Query(gt=0, le=100, description="TL/kWh")] = None,
        water_price: Annotated[float | None, Query(gt=0, le=2000, description="TL/m3")] = None,
        washes_per_week: Annotated[float | None, Query(gt=0, le=50)] = None,
    ):
        self.costs = {"electricity_price": electricity_price, "water_price": water_price,
                      "washes_per_week": washes_per_week}
        self.custom_costs = any(v is not None for v in self.costs.values())


class Personal(OwnCosts):
    """OwnCosts plus the user's own weights, which do change the score."""

    def __init__(
        self,
        weights: Annotated[str | None, Query(max_length=300, description="criterion:weight, comma separated")] = None,
        electricity_price: Annotated[float | None, Query(gt=0, le=100, description="TL/kWh")] = None,
        water_price: Annotated[float | None, Query(gt=0, le=2000, description="TL/m3")] = None,
        washes_per_week: Annotated[float | None, Query(gt=0, le=50)] = None,
    ):
        super().__init__(electricity_price, water_price, washes_per_week)
        self.weights = None
        if weights:
            try:
                self.weights = {k.strip(): float(v) for k, v in (part.split(":") for part in weights.split(","))}
            except ValueError as exc:
                raise HTTPException(422, "weights biçimi: kriter:ağırlık,kriter:ağırlık") from exc


OFFLINE_REASONS = frozenset(get_args(OfflineReason))
LLM_ERRORS = {"timeout": (504, "Asistan zamanında cevap vermedi, birazdan tekrar deneyin."),
              "rate_limited": (429, "Asistanın kotası doldu, biraz sonra tekrar deneyin."),
              "truncated": (502, "Asistanın cevabı yarıda kesildi, lütfen tekrar deneyin.")}


def create_app(path: Path | None = None, llm: TextGenerator | None = None,
               chat: ChatSettings | None = None) -> FastAPI:
    """llm is built from GEMINI_API_KEY when not given; without a key only quick actions work."""
    store = Store(path or db_path())
    cfg = categories_config()
    chat = chat or chat_settings()
    if llm is None and chat.api_key:
        llm = GeminiClient(chat.api_key, chat.model, chat.timeout_s)
    limiter = RateLimiter(chat.max_per_minute)
    llm_health = LlmHealth(llm.check) if llm is not None else None
    aspect_ids = list(aspects_config()["aspects"].keys())
    scorer = WeightedScorer(cfg)

    app = FastAPI(title="GreenChoice API", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                       allow_methods=["*"], allow_headers=["*"])

    def summary(row: dict, score: float, label: str, lang: str, method: str | None = None,
                weights: dict[str, float] | None = None, costs: dict | None = None) -> ProductSummary:
        """row: product_features columns. method: the one that gave the score (None = our weighted sum)."""
        cost = lifetime_cost(row, cfg, **(costs or {}))
        points = scorer.points(row, weights) if method in (None, scorer.method) else {}
        return ProductSummary(
            id=row["product_id"], name=row["name"], brand=row.get("brand"),
            category=row["category"], price_tl=row.get("price_tl"),
            energy_class=row.get("energy_class"), score=score, label=label,
            label_text=label_text(label, lang), low_data=is_low_data(row.get("n_reviews")),
            n_reviews=int(row.get("n_reviews") or 0),
            points={k: round(v, 2) for k, v in points.items()},
            imputed=[c for c in (row.get("imputed") or "").split(",") if c],
            total_cost_tl=None if cost is None else cost.total_tl,
        )

    def detail(product_id: str, lang: str, personal: Personal) -> ProductDetail:
        row = store.row(product_id)
        s = store.scores.loc[product_id]
        cat_cfg = cfg["categories"][row["category"]]
        imputed = [c for c in (row.get("imputed") or "").split(",") if c]
        group = store.features[store.features["category"] == row["category"]]
        method = s["method"] if personal.weights is None else scorer.method
        score, label = float(s["score"]), s["label"]
        breakdown = []
        scored = store.scores
        if personal.weights is not None:
            try:
                scored = scorer.score(group, personal.weights).set_index("product_id")
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            own = scored.loc[product_id]
            score, label = float(own["score"]), own["label"]
            explanations = build_explanations(row, own["contributions"], imputed, cfg["criteria"],
                                              cat_cfg["lifetime_years"], lang=lang)
        else:
            explanations = localize_explanations(json.loads(s["explanations_json"]), row,
                                                 cfg["criteria"], cat_cfg["lifetime_years"], lang)
        if method == scorer.method:  # other methods are not a weighted sum
            breakdown = [CriterionPoints(**line) for line in scorer.breakdown(group, product_id, personal.weights)]
        cost = lifetime_cost(row, cfg, **personal.costs)
        return ProductDetail(
            **summary(row, score, label, lang, method, personal.weights, personal.costs).model_dump(),
            model_code=row.get("model_code"), url=row.get("url"),
            specs={k: row.get(k) for k in SPEC_FIELDS if row.get(k) is not None},
            annual_kwh=row.get("annual_kwh"), tco_tl=row.get("tco_tl"),
            lifetime_years=cat_cfg["lifetime_years"],
            sub_scores=json.loads(s["sub_scores_json"]),
            explanations=[Explanation(**e) for e in explanations],
            breakdown=breakdown,
            cost=None if cost is None else CostBreakdown(
                price_tl=cost.price_tl, years=cost.years, electricity_tl_per_year=cost.electricity_tl_per_year,
                water_tl_per_year=cost.water_tl_per_year, total_tl=cost.total_tl, custom=personal.custom_costs),
            review_stats=ReviewStats(
                n_reviews=int(row.get("n_reviews") or 0),
                rating_avg=row.get("rating_avg") or row.get("review_rating_avg"),
                rating_count=row.get("rating_count"),
                aspects={a: AspectCount(pos=int(row.get(f"{a}_pos") or 0),
                                        neg=int(row.get(f"{a}_neg") or 0)) for a in aspect_ids},
            ),
            method=method,
            shop=shop_name(row["source"]),
            other_listings=[other_listing(i, scored) for i in other_listing_ids(group, product_id)],
        )

    def other_listing(product_id: str, scored: pd.DataFrame) -> OtherListing:
        """scored: score and label per product id, under the same weights as the page."""
        row = store.row(product_id)
        return OtherListing(id=product_id, shop=shop_name(row["source"]), price_tl=row.get("price_tl"),
                            score=float(scored.loc[product_id, "score"]), label=scored.loc[product_id, "label"],
                            low_data=is_low_data(row.get("n_reviews")))

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "db_exists": store.path.exists()}

    @app.get("/api/categories", response_model=list[Category])
    def categories(lang: Language = LANG):
        store.ensure_loaded()
        counts = store.features["category"].value_counts()
        return [
            Category(id=cid, name=display_name(c, lang), product_count=int(counts.get(cid, 0)),
                     lifetime_years=c["lifetime_years"],
                     criteria=[Criterion(id=k, name=display_name(cfg["criteria"][k], lang),
                                         weight=w)
                               for k, w in c["weights"].items()])
            for cid, c in cfg["categories"].items()
        ]

    @app.get("/api/products", response_model=list[ProductSummary])
    def products(own: Annotated[OwnCosts, Depends()], category: str | None = None, q: str | None = None,
                 label: str | None = None,
                 sort: str = Query("score", pattern="^(score|price|tco)$"),
                 limit: int = Query(100, ge=1, le=500), lang: Language = LANG):
        store.ensure_loaded()
        df = store.features.join(store.scores[["score", "label", "method"]], on="product_id")
        if category:
            df = df[df["category"] == category]
        if label:
            df = df[df["label"] == label]
        if q:
            text = (df["name"].fillna("") + " " + df["brand"].fillna("")).map(search_key)
            df = df[text.str.contains(search_key(q), regex=False)]
        key, asc = {"score": ("score", False), "price": ("price_tl", True),
                    "tco": ("tco_tl", True)}[sort]
        df = df.sort_values(key, ascending=asc, na_position="last").head(limit)
        return [summary({k: _clean(v) for k, v in r.items()}, float(r["score"]), r["label"], lang,
                        r["method"], costs=own.costs)
                for r in df.to_dict("records")]

    @app.get("/api/products/{product_id}", response_model=ProductDetail)
    def product(product_id: str, personal: Annotated[Personal, Depends()], lang: Language = LANG):
        return detail(product_id, lang, personal)

    @app.get("/api/products/{product_id}/explain", response_model=list[Explanation])
    def explain(product_id: str, personal: Annotated[Personal, Depends()], lang: Language = LANG):
        return detail(product_id, lang, personal).explanations

    @app.get("/api/cost-options", response_model=CostOptions)
    def cost_options():
        """Standard tariffs with their sources, for the "your own use" panel."""
        d = cfg["defaults"]
        electricity, water = d["tariffs"]["electricity"], d["tariffs"]["water"]
        return CostOptions(
            electricity=Tariff(price=d["electricity_price_tl_per_kwh"], source=electricity["source"],
                               date=electricity["date"], higher_tier=electricity["higher_tier_tl_per_kwh"]),
            water=Tariff(price=d["water_price_tl_per_m3"], source=water["source"], date=water["date"]),
            washes_per_week=cfg["categories"]["washing_machine"]["annual_cycles"] / WEEKS_PER_YEAR)

    @app.get("/api/compare", response_model=list[ProductDetail])
    def compare(personal: Annotated[Personal, Depends()],
                ids: str = Query(..., description="Virgülle ayrılmış 2-4 ürün id'si"),
                lang: Language = LANG):
        id_list = [i.strip() for i in ids.split(",") if i.strip()]
        if not 2 <= len(id_list) <= 4:
            raise HTTPException(422, "Karşılaştırma için 2-4 ürün seçin")
        return [detail(i, lang, personal) for i in id_list]

    @app.post("/api/score", response_model=list[ProductSummary])
    def custom_score(req: CustomScoreRequest, own: Annotated[OwnCosts, Depends()], lang: Language = LANG):
        """Kullanıcının kriter ağırlıklarıyla bir kategoriyi yeniden skorlar (ağırlık slider'ı)."""
        store.ensure_loaded()
        if req.category not in cfg["categories"]:
            raise HTTPException(404, f"Bilinmeyen kategori: {req.category}")
        feats = store.features[store.features["category"] == req.category]
        try:
            scored = score_products(feats, req.weights, cfg)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        by_id = feats.set_index("product_id")
        scored = scored.sort_values("score", ascending=False)
        return [summary({"product_id": r["product_id"],
                         **{k: _clean(v) for k, v in by_id.loc[r["product_id"]].items()}},
                        float(r["score"]), r["label"], lang, weights=req.weights, costs=own.costs)
                for _, r in scored.iterrows()]

    def scored(category: str | None) -> pd.DataFrame:
        store.ensure_loaded()
        if category is not None and category not in cfg["categories"]:
            raise HTTPException(404, f"Bilinmeyen kategori: {category}")
        df = store.features.join(store.scores[["score", "label", "method", "sub_scores_json"]], on="product_id")
        return df if category is None else df[df["category"] == category]

    def summaries(df: pd.DataFrame, ids: list[str], lang: str) -> list[ProductSummary]:
        rows = df.set_index("product_id")
        return [summary({"product_id": i, **{k: _clean(v) for k, v in rows.loc[i].items()}},
                        float(rows.loc[i, "score"]), rows.loc[i, "label"], lang, rows.loc[i, "method"])
                for i in ids]

    @app.get("/api/chat/status", response_model=ChatStatus)
    def chat_status():
        if llm_health is None:
            return ChatStatus(state="no_key", model=None)
        reason = llm_health.status()
        if reason is None:
            return ChatStatus(state="online", model=chat.model)
        return ChatStatus(state="offline", reason=reason if reason in OFFLINE_REASONS else "unavailable",
                          model=chat.model)

    @app.post("/api/chat", response_model=ChatResponse)
    def chat_answer(req: ChatRequest, lang: Language = LANG):
        """Quick actions from our own data; free questions: the LLM reads them, our code answers."""
        df = scored(req.category)
        if req.action is not None:
            return ChatResponse(source="data", action=req.action, reply=None,
                                products=summaries(df, quick.pick(df, req.action), lang),
                                compare=req.action == "compare")
        if llm is None or llm_health is None:
            raise HTTPException(503, "Serbest sorular kapalı: sunucuda GEMINI_API_KEY tanımlı değil. "
                                     "Hızlı işlemler çalışıyor.")
        if llm_health.status() is not None:
            raise HTTPException(503, "Asistan şu an çevrimdışı: Google'a ulaşılamıyor ya da API anahtarı "
                                     "reddedildi. Hızlı işlemler çalışıyor.")
        if not limiter.allow():
            raise HTTPException(429, "Dakikalık soru sınırı doldu, biraz sonra tekrar deneyin.")
        products = scored(None)
        try:
            result = answer.ask(llm, products, req.message, lang, req.category)
        except LlmError as exc:
            llm_health.record(exc)
            status, message = LLM_ERRORS.get(exc.kind, (502, "Asistana şu an ulaşılamıyor."))
            raise HTTPException(status, message) from exc
        llm_health.record(None)
        return ChatResponse(source="llm", action=None, reply=result.reply,
                            products=summaries(products, result.ids, lang), compare=result.compare)

    return app


app = create_app()
