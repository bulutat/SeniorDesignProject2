// Numbers behind the detailed comparison (decision 35). Pure functions, no API calls.
import { bestIndexes, energyRank, type Better } from "./compareBest";
import type { ProductDetail, ProductSummary } from "./types";

export const MIN_MENTIONS = 5; // fewer mentions of a topic are shown as text, never as a bar
const MIN_VOTES = 10; // a user rating with fewer votes is never "best" (same limit as the assistant)

// "1 Altus": the number tells two products of the same brand apart.
export const shortName = (p: ProductSummary, i: number) => `${i + 1} ${p.brand ?? p.name.split(" ")[0]}`;

export type MetricId =
  | "score" | "price" | "total" | "annual" | "water" | "noise" | "warranty" | "rating";

interface Metric {
  id: MetricId;
  value: (p: ProductDetail) => number | null;
  better: Better;
}

const spec = (p: ProductDetail, key: string): number | null => {
  const v = p.specs[key];
  return typeof v === "number" ? v : null;
};
export const waterPerWash = (p: ProductDetail) => spec(p, "water_l_per_cycle");
export const noiseDb = (p: ProductDetail) => spec(p, "noise_db");
export const warrantyYears = (p: ProductDetail) => spec(p, "warranty_years");
export const capacity = (p: ProductDetail) => spec(p, "capacity");

const round1 = (v: number | null) => (v == null ? null : Math.round(10 * v) / 10);

// Score and rating are compared as they are shown, so two equal numbers never have one winner.
// Capacity is not here: a larger machine is a different need, not a better value.
const METRICS: Metric[] = [
  { id: "score", value: (p) => Math.round(p.score), better: "higher" },
  { id: "price", value: (p) => p.price_tl, better: "lower" },
  { id: "total", value: (p) => p.cost?.total_tl ?? null, better: "lower" },
  { id: "annual", value: (p) => p.annual_kwh, better: "lower" },
  { id: "water", value: waterPerWash, better: "lower" },
  { id: "noise", value: noiseDb, better: "lower" },
  { id: "warranty", value: warrantyYears, better: "higher" },
  { id: "rating", better: "higher",
    value: (p) => ((p.review_stats.rating_count ?? 0) >= MIN_VOTES ? round1(p.review_stats.rating_avg) : null) },
];

export type Winners = Record<MetricId, Set<number>>;

export const winners = (items: ProductDetail[]): Winners =>
  Object.fromEntries(METRICS.map((m) => [m.id, bestIndexes(items.map(m.value), m.better)])) as Winners;

export const bestClass = (items: ProductDetail[]) =>
  bestIndexes(items.map((p) => energyRank(p.energy_class)), "lower");

export const winsOf = (all: Winners, i: number): MetricId[] =>
  METRICS.map((m) => m.id).filter((id) => all[id].has(i));

// Products of the same category as the compared ones, or none when that is not the list on the page
// (the assistant can compare products of the other category).
export const sameCategory = (items: ProductDetail[], listed: ProductSummary[]) =>
  items.every((p) => listed.length > 0 && p.category === listed[0].category) ? listed : [];

export const rankOf = (p: ProductSummary, listed: ProductSummary[]) =>
  1 + listed.filter((x) => x.score > p.score).length;

// The category's average value of a criterion. The API sends the distance to it in points:
// impact = weight x (value - average). A criterion with weight 0 has no distance to read it from.
export function categoryAverage(p: ProductDetail, criterion: string): number | null {
  const line = p.breakdown.find((l) => l.criterion === criterion);
  return line && line.weight > 0 ? line.value - line.impact / line.weight : null;
}

export interface CostBar {
  price: number;
  electricity: number;
  water: number;
  total: number | null; // null: the consumption is unknown, so only the price can be drawn
  aboveLowest: number | null; // TL above the lowest known total
}

export function costBars(items: ProductDetail[]): { bars: CostBar[]; longest: number; unknown: boolean } {
  const totals = items.flatMap((p) => p.cost?.total_tl ?? []);
  const lowest = Math.min(...totals);
  const bars = items.map(({ cost, price_tl }): CostBar =>
    cost
      ? { price: cost.price_tl, electricity: cost.years * cost.electricity_tl_per_year,
          water: cost.years * cost.water_tl_per_year, total: cost.total_tl,
          aboveLowest: totals.length > 1 ? cost.total_tl - lowest : null }
      : { price: price_tl ?? 0, electricity: 0, water: 0, total: null, aboveLowest: null });
  return { bars, longest: Math.max(...bars.map((b) => b.total ?? b.price), 1), unknown: totals.length < items.length };
}

// Whole percent of positive mentions. 0 and 100 are kept for "none" and "all": 199 of 200 is 99, not 100.
export function positivePercent(pos: number, neg: number): number {
  if (neg === 0) return 100;
  if (pos === 0) return 0;
  return Math.min(99, Math.max(1, Math.round((100 * pos) / (pos + neg))));
}

// Topics that at least one product's reviews mention, most mentioned first.
export function mentionedTopics(items: ProductDetail[]): string[] {
  const total = new Map<string, number>();
  for (const p of items) {
    for (const [topic, { pos, neg }] of Object.entries(p.review_stats.aspects)) {
      total.set(topic, (total.get(topic) ?? 0) + pos + neg);
    }
  }
  return [...total].filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).map(([topic]) => topic);
}
