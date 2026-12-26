// How much of the data of one category is known. Pure, so that it can be tested.
import type { ProductSummary } from "./types";

// Fewer reviews than this give no recommendation. Same value as min_reviews_for_label in
// config/categories.yaml; update both together.
export const MIN_REVIEWS = 5;

export interface Coverage {
  total: number;
  reviews: number;
  fields: { price: number; energyClass: number; totalCost: number; enoughReviews: number };
  criteria: Record<string, number> | null; // products with real data, not the category median
}

type Item = Pick<ProductSummary, "price_tl" | "energy_class" | "total_cost_tl" | "n_reviews" | "points" | "imputed">;

export function coverage(items: Item[], criteria: string[], minReviews = MIN_REVIEWS): Coverage | null {
  if (!items.length) return null;
  const count = (has: (item: Item) => boolean) => items.filter(has).length;
  const scored = items.filter((p) => Object.keys(p.points).length > 0);
  return {
    total: items.length,
    reviews: items.reduce((sum, p) => sum + p.n_reviews, 0),
    fields: {
      price: count((p) => p.price_tl !== null),
      energyClass: count((p) => p.energy_class !== null),
      totalCost: count((p) => p.total_cost_tl !== null),
      enoughReviews: count((p) => p.n_reviews >= minReviews),
    },
    criteria: scored.length === items.length
      ? Object.fromEntries(criteria.map((id) => [id, count((p) => !p.imputed.includes(id))]))
      : null,
  };
}
