// src/greenchoice/schemas.py ile birebir aynı tutulmalı.

export type Label = "recommended" | "neutral" | "not_recommended";

// Optional ?lang= on every endpoint (schemas.Language).
export type Language = "tr" | "en" | "de";

export interface Criterion {
  id: string;
  name: string;
  weight: number;
}

export interface Category {
  id: string;
  name: string;
  product_count: number;
  lifetime_years: number; // the years a lifetime cost is counted over
  criteria: Criterion[];
}

export interface Explanation {
  criterion: string;
  criterion_name: string;
  direction: "positive" | "negative";
  impact: number;
  text: string;
}

export interface ProductSummary {
  id: string;
  name: string;
  brand: string | null;
  category: string;
  price_tl: number | null;
  energy_class: string | null;
  score: number;
  label: Label;
  label_text: string;
  low_data: boolean; // too few reviews for a recommended / not recommended verdict
  n_reviews: number;
  points: Record<string, number>; // points per criterion, summing to the score; {} for another method
  imputed: string[]; // criteria without data, filled with the category median
  total_cost_tl: number | null; // lifetime cost, with the user's own tariffs when given
}

export interface ReviewStats {
  n_reviews: number;
  rating_avg: number | null;
  rating_count: number | null;
  aspects: Record<string, { pos: number; neg: number }>;
}

// One line of the score calculation: value x weight = points; the points sum to the score.
export interface CriterionPoints {
  criterion: string;
  weight: number; // 0-1
  value: number; // 0-100
  points: number;
  impact: number; // against the category average
}

export interface CostBreakdown {
  price_tl: number;
  years: number;
  electricity_tl_per_year: number;
  water_tl_per_year: number;
  total_tl: number;
  custom: boolean;
}

export interface Tariff {
  price: number;
  higher_tier: number | null;
  source: string;
  date: string;
}

export interface CostOptions {
  electricity: Tariff;
  water: Tariff;
  washes_per_week: number;
}

// The same product in another shop (decision 47), scored like the page it is shown on.
export interface OtherListing {
  id: string;
  shop: string;
  price_tl: number | null;
  score: number;
  label: Label;
  low_data: boolean;
}

export interface ProductDetail extends ProductSummary {
  model_code: string | null;
  url: string | null;
  specs: Record<string, number | string | null>;
  annual_kwh: number | null;
  tco_tl: number | null;
  lifetime_years: number;
  sub_scores: Record<string, number>;
  explanations: Explanation[];
  breakdown: CriterionPoints[]; // empty when the score is not a weighted sum
  cost: CostBreakdown | null;
  review_stats: ReviewStats;
  method: string;
  shop: string;
  other_listings: OtherListing[];
}

// Chat assistant (decision 25). Quick actions are answered from our data, free questions by the LLM.
export type QuickAction =
  | "energy" | "rating" | "value" | "compare" | "under_15000" | "class_a" | "rating_48";

export interface ChatResponse {
  source: "data" | "llm";
  action: QuickAction | null;
  reply: string | null; // LLM text; quick-action texts are written by the interface in its language
  products: ProductSummary[];
  compare: boolean;
}

export type OfflineReason = "auth" | "model" | "timeout" | "rate_limited" | "unavailable";

// online: Google answers with this key; offline: key set but rejected or unreachable; no_key: quick actions only
export interface ChatStatus {
  state: "online" | "offline" | "no_key";
  reason: OfflineReason | null;
  model: string | null;
}
