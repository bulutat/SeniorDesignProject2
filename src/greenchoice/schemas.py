"""API sözleşmesi (Pydantic modelleri).

frontend/src/types.ts bu modellerin TypeScript karşılığıdır; biri değişirse diğeri de güncellenir.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Label = Literal["recommended", "neutral", "not_recommended"]
# Interface language for names, labels and explanation texts (greenchoice.i18n.LANGUAGES).
Language = Literal["tr", "en", "de"]


class Criterion(BaseModel):
    id: str
    name: str
    weight: float


class Category(BaseModel):
    id: str
    name: str
    product_count: int
    lifetime_years: int = Field(description="Years the lifetime cost is counted over")
    criteria: list[Criterion]


class Explanation(BaseModel):
    criterion: str
    criterion_name: str
    direction: Literal["positive", "negative"]
    impact: float = Field(description="Kategori ortalamasına göre skora etkisi (puan)")
    text: str


class ProductSummary(BaseModel):
    id: str
    name: str
    brand: str | None
    category: str
    price_tl: float | None
    energy_class: str | None
    score: float
    label: Label
    label_text: str
    low_data: bool = Field(description="Kesin etiket için çok az yorum var (karar 26)")
    n_reviews: int = Field(description="Reviews that were analysed")
    points: dict[str, float] = Field(description="Points each criterion adds to the score (decision 33); "
                                     "empty when the score is not a weighted sum")
    imputed: list[str] = Field(description="Verisi eksik olup kategori medyanıyla doldurulan kriterler")
    total_cost_tl: float | None = Field(description="Lifetime cost, with the user's own tariffs when given")


class AspectCount(BaseModel):
    pos: int
    neg: int


class ReviewStats(BaseModel):
    n_reviews: int
    rating_avg: float | None
    rating_count: int | None
    aspects: dict[str, AspectCount]


class CriterionPoints(BaseModel):
    """One line of the score calculation: value x weight = points (decision 31)."""

    criterion: str
    weight: float = Field(description="Share of the score, 0-1")
    value: float = Field(description="The product's value on this criterion, 0-100")
    points: float = Field(description="Points added to the score; all lines sum to the score")
    impact: float = Field(description="Points above or below the category average")


class CostBreakdown(BaseModel):
    """Lifetime cost with the standard tariffs or with the user's own (decision 31)."""

    price_tl: float
    years: int
    electricity_tl_per_year: float
    water_tl_per_year: float
    total_tl: float
    custom: bool = Field(description="At least one value came from the user")


class Tariff(BaseModel):
    price: float
    higher_tier: float | None = None
    source: str
    date: str


class CostOptions(BaseModel):
    electricity: Tariff = Field(description="TL/kWh, taxes excluded")
    water: Tariff = Field(description="TL/m3, taxes excluded")
    washes_per_week: float = Field(description="The standard yearly washes divided by 52")


class OtherListing(BaseModel):
    """The same product in another shop (decision 47), scored like the page it is shown on."""

    id: str
    shop: str
    price_tl: float | None
    score: float
    label: Label
    low_data: bool


class ProductDetail(ProductSummary):
    model_code: str | None
    url: str | None
    specs: dict[str, float | str | None]
    annual_kwh: float | None
    tco_tl: float | None
    lifetime_years: int
    sub_scores: dict[str, float]
    explanations: list[Explanation]
    breakdown: list[CriterionPoints]
    cost: CostBreakdown | None
    review_stats: ReviewStats
    method: str
    shop: str
    other_listings: list[OtherListing]


class CustomScoreRequest(BaseModel):
    category: str
    weights: dict[str, float]


QuickActionName = Literal["energy", "rating", "value", "compare", "under_15000", "class_a", "rating_48"]


class ChatRequest(BaseModel):
    """Exactly one of `action` (answered from our data) or `message` (answered by the LLM)."""

    action: QuickActionName | None = None
    message: str | None = Field(None, max_length=500)
    category: str | None = None

    @model_validator(mode="after")
    def one_of_action_or_message(self) -> ChatRequest:
        if self.message is not None:
            self.message = self.message.strip() or None
        if (self.action is None) == (self.message is None):
            raise ValueError("ya bir hızlı işlem (action) ya da bir soru (message) gönderin, ikisini birden değil")
        return self


class ChatResponse(BaseModel):
    source: Literal["data", "llm"]
    action: QuickActionName | None
    reply: str | None = Field(description="LLM cevabı; hızlı işlemlerde boş (metni arayüz kendi dilinde yazar)")
    products: list[ProductSummary]
    compare: bool = Field(description="Ürünler karşılaştırma için önerildi")


OfflineReason = Literal["auth", "model", "timeout", "rate_limited", "unavailable"]


class ChatStatus(BaseModel):
    state: Literal["online", "offline", "no_key"] = Field(
        description="online: Google cevap veriyor; offline: anahtar var ama Google'a ulaşılamıyor "
        "ya da anahtar reddedildi; no_key: sunucuda anahtar yok (yalnızca hızlı işlemler)"
    )
    reason: OfflineReason | None = None
    model: str | None
