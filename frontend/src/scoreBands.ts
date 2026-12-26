// How the scores of one category are spread over the labels. Pure, so that it can be tested.
import type { ShownLabel } from "./listView";

export interface Column {
  from: number;
  total: number;
  counts: Record<ShownLabel, number>;
}

export interface ScoreBands {
  low: number; // the lowest and highest score: the two ends of the picture
  high: number;
  columns: Column[];
  counts: Record<ShownLabel, number>;
  recommendedFrom: number | null; // the lowest score that is recommended
  notRecommendedTo: number | null; // the highest score that is not recommended
}

const none = (): Record<ShownLabel, number> => ({ recommended: 0, neutral: 0, not_recommended: 0, low_data: 0 });

export function scoreBands(items: { score: number; label: ShownLabel }[], columnCount = 24): ScoreBands | null {
  if (!items.length) return null;
  const scores = items.map((p) => p.score);
  const low = Math.min(...scores);
  const high = Math.max(...scores);
  const n = high > low ? columnCount : 1;
  const width = (high - low) / n;
  const columns: Column[] = Array.from({ length: n }, (_, i) => ({ from: low + i * width, total: 0, counts: none() }));
  const counts = none();
  for (const { score, label } of items) {
    const column = columns[width ? Math.min(Math.floor((score - low) / width), n - 1) : 0];
    column.total += 1;
    column.counts[label] += 1;
    counts[label] += 1;
  }
  const of = (label: ShownLabel) => items.filter((p) => p.label === label).map((p) => p.score);
  const recommended = of("recommended");
  const rejected = of("not_recommended");
  return {
    low, high, columns, counts,
    recommendedFrom: recommended.length ? Math.min(...recommended) : null,
    notRecommendedTo: rejected.length ? Math.max(...rejected) : null,
  };
}
