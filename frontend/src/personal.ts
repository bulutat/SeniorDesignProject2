// The user's own choices (weights, tariffs, weekly washes) and the shareable address that keeps them.
// Pure functions. Everything read from an address is checked; anything unexpected is dropped.

export type Weights = Record<string, number>; // criterion -> 0 | 1 | 2 (WeightPanel levels)

export interface Costs {
  electricity: number | null; // TL/kWh; null = the standard tariff
  water: number | null; // TL/m3
  washes: number | null; // per week
}

export interface Personal {
  weights: Weights | null; // null = the category's default weights
  costs: Costs;
}

export const NO_COSTS: Costs = { electricity: null, water: null, washes: null };
// The same limits as the API (api/main.py, Personal).
export const COST_LIMITS: Record<keyof Costs, number> = { electricity: 100, water: 2000, washes: 50 };
export const MAX_COMPARE = 4; // the API's limit (/api/compare)

export const weightsText = (w: Weights) => Object.entries(w).map(([k, v]) => `${k}:${v}`).join(",");

export const costsQuery = (costs: Costs) => personalQuery({ weights: null, costs });

export function personalQuery({ weights, costs }: Personal): string {
  const q = new URLSearchParams();
  if (weights) q.set("weights", weightsText(weights));
  if (costs.electricity != null) q.set("electricity_price", String(costs.electricity));
  if (costs.water != null) q.set("water_price", String(costs.water));
  if (costs.washes != null) q.set("washes_per_week", String(costs.washes));
  const text = q.toString();
  return text && `&${text}`;
}

// "4,32" and "4.32" are both accepted; empty or impossible input is null.
export function readCost(text: string, kind: keyof Costs): number | null {
  const v = Number(text.trim().replace(",", "."));
  return text.trim() && Number.isFinite(v) && v > 0 && v <= COST_LIMITS[kind] ? v : null;
}

export interface Shared extends Personal {
  category: string | null;
  compareIds: string[];
  detailed: boolean; // the comparison opens with its charts
}

export function readShared(search: string): Shared {
  const q = new URLSearchParams(search);
  const pairs = (q.get("weights") ?? "").split(",").map((p) => /^([a-z_]+):([012])$/.exec(p));
  const weights = pairs.every(Boolean) ? Object.fromEntries(pairs.map((m) => [m![1], Number(m![2])])) : null;
  return {
    category: q.get("category"),
    compareIds: [...new Set((q.get("compare") ?? "").split(",").filter(Boolean))].slice(0, MAX_COMPARE),
    detailed: q.get("view") === "detailed",
    weights: weights && Object.values(weights).some((v) => v > 0) ? weights : null,
    costs: {
      electricity: readCost(q.get("electricity") ?? "", "electricity"),
      water: readCost(q.get("water") ?? "", "water"),
      washes: readCost(q.get("washes") ?? "", "washes"),
    },
  };
}

export function shareUrl(base: string, s: Shared): string {
  const url = new URL(base);
  url.search = "";
  url.hash = "";
  if (s.category) url.searchParams.set("category", s.category);
  url.searchParams.set("compare", s.compareIds.join(","));
  if (s.detailed) url.searchParams.set("view", "detailed");
  if (s.weights) url.searchParams.set("weights", weightsText(s.weights));
  for (const key of ["electricity", "water", "washes"] as const) {
    if (s.costs[key] != null) url.searchParams.set(key, String(s.costs[key]));
  }
  return url.toString();
}
