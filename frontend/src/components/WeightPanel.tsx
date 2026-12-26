import { useEffect, useState } from "react";
import { useI18n } from "../i18n";
import type { Weights } from "../personal";
import type { Category } from "../types";
import { LEVELS, defaultLevels, levelsOf, weightsFor, type Levels } from "../weightLevels";

interface Props {
  category: Category;
  weights: Weights | null; // the weights in use; null = the category's defaults
  onApply: (weights: Weights | null) => void;
}

export default function WeightPanel({ category, weights, onApply }: Props) {
  const { t } = useI18n();
  const [levels, setLevels] = useState<Levels>(() => levelsOf(category, weights));

  // Keyed on the id: a language switch reloads the category (new names) but must keep the choices.
  useEffect(() => setLevels(levelsOf(category, weights)), [category.id, weights]);

  const nothingSelected = Object.values(levels).every((l) => l === "none");
  const apply = () => onApply(weightsFor(category, levels));
  const reset = () => {
    setLevels(defaultLevels(category));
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
