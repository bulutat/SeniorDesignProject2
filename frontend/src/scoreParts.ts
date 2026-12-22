// The score as ordered parts for the strip and its colour keys (decision 33). Pure functions.
import type { Criterion } from "./types";

// Greens first (energy and money), then blues (what users say); colours are in styles/base.css.
const ORDER = ["energy_efficiency", "lifetime_cost", "price_advantage", "durability", "service", "satisfaction"];
const place = (id: string) => (ORDER.includes(id) ? ORDER.indexOf(id) : ORDER.length);

export const inStripOrder = <T,>(items: T[], id: (item: T) => string): T[] =>
  [...items].sort((a, b) => place(id(a)) - place(id(b)));

export const criterionClass = (id: string) => (ORDER.includes(id) ? `c-${id}` : "c-other");

export interface Part {
  id: string;
  points: number; // of the 100 the strip stands for
  className: string;
}

// A criterion without data is hatched: its points are the category's middle value, not the product's own.
export const scoreParts = (points: Record<string, number>, imputed: string[]): Part[] =>
  inStripOrder(Object.entries(points), ([id]) => id).map(([id, value]) => ({
    id, points: value, className: imputed.includes(id) ? "c-nodata" : criterionClass(id),
  }));

export const criterionNames = (criteria: Criterion[]): Record<string, string> =>
  Object.fromEntries(criteria.map((c) => [c.id, c.name]));
