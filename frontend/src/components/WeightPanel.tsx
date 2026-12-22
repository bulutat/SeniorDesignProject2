import { useEffect, useState } from "react";
import { useI18n } from "../i18n";
import type { Weights } from "../personal";
import type { Category } from "../types";

interface Props {
  category: Category;
  weights: Weights | null; // the weights in use; null = the category's defaults
  onApply: (weights: Weights | null) => void;
}

// Each choice is a relative weight; the API scales the weights so that they sum to 1.
// "Not important" leaves the criterion out of the score.
// Display texts are in i18n (weights.none / normal / high).
export const LEVELS = [
  { id: "none", weight: 0 },
  { id: "normal", weight: 1 },
  { id: "high", weight: 2 },
] as const;
type Level = (typeof LEVELS)[number]["id"];

// Starting choices follow the category's default weights (0.20 and above count as "very important").
export const levelFor = (weight: number): Level => (weight >= 0.2 ? "high" : weight > 0 ? "normal" : "none");
const defaults = (c: Category) =>
  Object.fromEntries(c.criteria.map((k) => [k.id, levelFor(k.weight)])) as Record<string, Level>;
export const toWeights = (levels: Record<string, Level>) =>
  Object.fromEntries(
    Object.entries(levels).map(([id, level]) => [id, LEVELS.find((l) => l.id === level)!.weight]),
  );

const levelsOf = (c: Category, weights: Weights | null): Record<string, Level> =>
  weights
    ? Object.fromEntries(c.criteria.map((k) => [k.id, LEVELS.find((l) => l.weight === weights[k.id])?.id ?? "none"]))
    : defaults(c);

export default function WeightPanel({ category, weights, onApply }: Props) {
  const { t } = useI18n();
  const [levels, setLevels] = useState<Record<string, Level>>(() => levelsOf(category, weights));

  // Keyed on the id: a language switch reloads the category (new names) but must keep the choices.
  useEffect(() => setLevels(levelsOf(category, weights)), [category.id, weights]);

  const nothingSelected = Object.values(levels).every((l) => l === "none");
  const apply = () => onApply(toWeights(levels));
  const reset = () => {
    setLevels(defaults(category));
    onApply(null);
  };

  return (
    <section id="settings" className="settings">
      <h2>{t.weights.title}</h2>
      <div className="weight-grid">
        {category.criteria.map((c) => (
          <fieldset key={c.id} className="level-group">
            <legend>{c.name}</legend>
            <div className="level-options">
              {LEVELS.map((l) => (
                <label key={l.id} className={levels[c.id] === l.id ? "chosen" : undefined}>
                  <input
                    type="radio"
                    name={`level-${c.id}`}
                    value={l.id}
                    checked={levels[c.id] === l.id}
                    onChange={() => setLevels({ ...levels, [c.id]: l.id })}
                  />
                  {t.weights[l.id]}
                </label>
              ))}
            </div>
          </fieldset>
        ))}
      </div>
      {nothingSelected && (
        <p className="weight-note">{t.weights.pickOne}</p>
      )}
      <div className="weight-actions">
        <button type="button" className="btn primary" onClick={apply} disabled={nothingSelected}>{t.weights.apply}</button>
        <button type="button" className="btn" onClick={reset}>{t.weights.reset}</button>
      </div>
    </section>
  );
}
