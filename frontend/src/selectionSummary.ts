// What can be said about the chosen products from our own data. Pure, so that it can be tested.
import type { ProductSummary } from "./types";

export type Picked = Pick<ProductSummary, "id" | "score" | "price_tl" | "total_cost_tl" | "points" | "imputed">;

export interface SelectionSummary {
  order: string[]; // ids, best score first
  traits: Record<string, { best: string | null; worst: string | null }>; // criterion ids
  lead: null | { tie: true; score: number } | { tie: false; first: string; second: string; reason: string | null };
  cheapest: string | null;
  lowestTotal: { id: string; unknown: number } | null; // unknown: products without a total cost
}

// The criterion values (0-100) behind the points, of the criteria that have real data.
function traits(p: Picked, weights: Record<string, number>) {
  const known = Object.keys(weights)
    .filter((c) => weights[c] > 0 && c in p.points && !p.imputed.includes(c))
    .sort((a, b) => weights[b] - weights[a]) // of equal values, the heavier criterion is named
    .map((c) => ({ c, value: Math.round(p.points[c] / weights[c]) }));
  const best = known.reduce<(typeof known)[number] | null>((m, x) => (!m || x.value > m.value ? x : m), null);
  const worst = known.reduce<(typeof known)[number] | null>((m, x) => (!m || x.value < m.value ? x : m), null);
  if (!best || !worst || best.value === worst.value) return { best: null, worst: null };
  return { best: best.c, worst: worst.c };
}

// The one product with the lowest known amount; null when there is nothing to compare it with.
function lowest(items: Picked[], amount: (p: Picked) => number | null): string | null {
  const known = items.filter((p) => amount(p) !== null);
  if (known.length < 2) return null;
  const min = Math.min(...known.map((p) => amount(p) as number));
  const at = known.filter((p) => amount(p) === min);
  return at.length === 1 ? at[0].id : null;
}

function lead([first, second]: Picked[]): SelectionSummary["lead"] {
  if (!second) return null;
  if (Math.round(first.score) === Math.round(second.score)) return { tie: true, score: Math.round(first.score) };
  let reason: string | null = null;
  let most = 0;
  for (const c of Object.keys(first.points)) {
    if (first.imputed.includes(c) || second.imputed.includes(c) || !(c in second.points)) continue;
    const gap = first.points[c] - second.points[c];
    if (gap > most) [reason, most] = [c, gap];
  }
  return { tie: false, first: first.id, second: second.id, reason };
}

export function summarizeSelection(products: Picked[], weights: Record<string, number>): SelectionSummary {
  const ordered = [...products].sort((a, b) => b.score - a.score);
  const total = lowest(ordered, (p) => p.total_cost_tl);
  return {
    order: ordered.map((p) => p.id),
    traits: Object.fromEntries(ordered.map((p) => [p.id, traits(p, weights)])),
    lead: lead(ordered),
    cheapest: ordered.some((p) => p.price_tl === null) ? null : lowest(ordered, (p) => p.price_tl),
    lowestTotal: total === null ? null : { id: total, unknown: ordered.filter((p) => p.total_cost_tl === null).length },
  };
}
