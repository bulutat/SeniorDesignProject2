// Scales and label places for the price and score chart (decision 35). Pure functions.
import type { ProductSummary } from "./types";

export interface Scale {
  ticks: number[];
  at: (v: number) => number; // 0-1 along the axis
}

const MAX_TICKS = 6;

// Round steps (1, 2 or 5 times a power of ten, at least 1) that cover every value.
export function niceScale(values: number[]): Scale {
  const low = Math.min(...values);
  const high = Math.max(...values);
  const power = 10 ** Math.floor(Math.log10(Math.max(high - low, 10)) - 1);
  const step = [1, 2, 5, 10, 20, 50].map((k) => k * power)
    .find((s) => Math.ceil(high / s) - Math.floor(low / s) < MAX_TICKS) ?? 100 * power;
  const start = Math.floor(low / step) * step;
  const end = Math.max(Math.ceil(high / step) * step, start + step);
  const count = Math.round((end - start) / step);
  return {
    ticks: Array.from({ length: count + 1 }, (_, i) => start + i * step),
    at: (v) => (v - start) / (end - start),
  };
}

export interface Dot {
  id: string;
  x: number; // px from the left
  y: number; // px from the top
}

export const priced = (products: ProductSummary[]) =>
  products.filter((p): p is ProductSummary & { price_tl: number } => p.price_tl != null);

export function nearest(dots: Dot[], x: number, y: number, reach: number): string | null {
  let best: string | null = null;
  let distance = reach;
  for (const d of dots) {
    const gap = Math.hypot(d.x - x, d.y - y);
    if (gap <= distance) [best, distance] = [d.id, gap];
  }
  return best;
}

interface Box { left: number; top: number; right: number; bottom: number }
const LABEL_HEIGHT = 20;
const GAP = 9; // between a dot's centre and its label
const DOT = 7;
const BESIDE = 12; // px; a label farther than this from its dot gets a line to it
const clamp = (v: number, low: number, high: number) => Math.min(high, Math.max(low, v));
const overlap = (a: Box, b: Box) =>
  Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) *
  Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));

const ROWS = [0, -1, 1, -2, 2, -3, 3]; // label heights above or below the dot

// The top left corner of each label: to the right, to the left or in the middle, on the row
// nearest to its dot where it covers no other dot or label and stays inside the plot. `line` is the
// point of the label nearest to the dot, for a connecting line when the label is not beside it.
export function placeLabels(dots: (Dot & { width: number })[], plotWidth: number, plotHeight: number) {
  const plot: Box = { left: 0, top: 0, right: plotWidth, bottom: plotHeight };
  const taken: Box[] = dots.map((d) => ({ left: d.x - DOT, top: d.y - DOT, right: d.x + DOT, bottom: d.y + DOT }));
  return dots.map((d) => {
    const lefts = [d.x + GAP, d.x - GAP - d.width, d.x - d.width / 2];
    const options = ROWS.flatMap((row) => lefts.map((left) => {
      const top = d.y - LABEL_HEIGHT / 2 + row * LABEL_HEIGHT;
      const box: Box = { left, top, right: left + d.width, bottom: top + LABEL_HEIGHT };
      const outside = d.width * LABEL_HEIGHT - overlap(box, plot);
      const covered = taken.reduce((sum, b) => sum + overlap(box, b), 0);
      return { box, cost: 4 * outside + covered + 10 * Math.abs(row) };
    }));
    const { box } = options.reduce((best, o) => (o.cost < best.cost ? o : best));
    taken.push(box);
    const end = { x: clamp(d.x, box.left, box.right), y: clamp(d.y, box.top, box.bottom) };
    return { id: d.id, left: box.left, top: box.top, line: Math.hypot(end.x - d.x, end.y - d.y) > BESIDE ? end : null };
  });
}
