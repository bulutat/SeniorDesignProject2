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


class AspectCount(BaseModel):
    pos: int
    neg: int


class ReviewStats(BaseModel):
    n_reviews: int
    rating_avg: float | None
    rating_count: int | None
    aspects: dict[str, AspectCount]


class ProductDetail(ProductSummary):
    model_code: str | None
    url: str | None
    specs: dict[str, float | str | None]
    annual_kwh: float | None
    tco_tl: float | None
    lifetime_years: int
    sub_scores: dict[str, float]
    imputed: list[str] = Field(description="Verisi eksik olup kategori medyanıyla doldurulan kriterler")
    explanations: list[Explanation]
    review_stats: ReviewStats
    method: str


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
