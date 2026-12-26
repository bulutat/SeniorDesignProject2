// The three choices of the "My priorities" panel, and the weights they stand for.
import type { Weights } from "./personal";
import type { Category } from "./types";

// Each choice is a relative weight; the API scales the weights so that they sum to 1.
// "Not important" leaves the criterion out of the score.
// Display texts are in i18n (weights.none / normal / high).
export const LEVELS = [
  { id: "none", weight: 0 },
  { id: "normal", weight: 1 },
  { id: "high", weight: 2 },
] as const;
export type Level = (typeof LEVELS)[number]["id"];
export type Levels = Record<string, Level>;

// Starting choices follow the category's default weights (0.20 and above count as "very important").
export const levelFor = (weight: number): Level => (weight >= 0.2 ? "high" : weight > 0 ? "normal" : "none");

export const defaultLevels = (c: Category): Levels =>
  Object.fromEntries(c.criteria.map((k) => [k.id, levelFor(k.weight)]));

export const levelsOf = (c: Category, weights: Weights | null): Levels =>
  weights
    ? Object.fromEntries(c.criteria.map((k) => [k.id, LEVELS.find((l) => l.weight === weights[k.id])?.id ?? "none"]))
    : defaultLevels(c);

const toWeights = (levels: Levels): Weights =>
  Object.fromEntries(Object.entries(levels).map(([id, level]) => [id, LEVELS.find((l) => l.id === level)!.weight]));

// The weights to rank with for these choices; null = the category's defaults. The starting choices
// only round the default weights, so sending them back unchanged would reorder the list.
export const weightsFor = (c: Category, levels: Levels): Weights | null =>
  c.criteria.every((k) => levels[k.id] === levelFor(k.weight)) ? null : toWeights(levels);
