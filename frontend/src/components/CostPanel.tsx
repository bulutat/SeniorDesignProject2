import { useEffect, useState } from "react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { NO_COSTS, readCost, type Costs } from "../personal";
import type { CostOptions } from "../types";

interface Props {
  category: string;
  costs: Costs;
  onApply: (costs: Costs) => void;
}

type Field = keyof Costs;
type Texts = Record<Field, string>;
const FIELDS: Field[] = ["electricity", "water", "washes"];
const EMPTY: Texts = { electricity: "", water: "", washes: "" };

// Own electricity and water price and weekly washes. An empty box means the standard value, shown as
// the placeholder with its official source. Changes the lifetime cost only, never the score.
export default function CostPanel({ category, costs, onApply }: Props) {
  const { t, formatNum } = useI18n();
  const [options, setOptions] = useState<CostOptions | null>(null);
  const [texts, setTexts] = useState<Texts>(EMPTY);

  useEffect(() => {
    api.costOptions().then(setOptions).catch(() => setOptions(null));
  }, []);
  // Plain digits, not formatNum: a thousands separator ("1,000") would be read back as a decimal.
  useEffect(() => {
    const text = (v: number | null) => (v == null ? "" : String(v));
    setTexts({ electricity: text(costs.electricity), water: text(costs.water), washes: text(costs.washes) });
  }, [costs]);

  if (!options) return null;
  // A refrigerator uses no water and is not started per week.
  const shown = category === "washing_machine" ? FIELDS : FIELDS.slice(0, 1);
  const standard: Record<Field, number> = {
    electricity: options.electricity.price, water: options.water.price, washes: options.washes_per_week,
  };
  const note: Texts = {
    electricity: t.costs.source(options.electricity.source, options.electricity.date),
    water: t.costs.source(options.water.source, options.water.date),
    washes: t.costs.washesSource,
  };
  const higher = options.electricity.higher_tier;
  const wrong = shown.filter((f) => texts[f].trim() !== "" && readCost(texts[f], f) == null);
  const apply = () => {
    const next = { ...costs };
    for (const f of shown) next[f] = readCost(texts[f], f);
    onApply(next);
  };

  return (
    <section id="settings" className="settings">
      <h2>{t.costs.title}</h2>
      <form onSubmit={(e) => { e.preventDefault(); if (!wrong.length) apply(); }}>
        <p className="muted">{t.costs.intro}</p>
        <div className="weight-grid">
          {shown.map((f) => (
            <div key={f} className="cost-field">
              <label htmlFor={`cost-${f}`}>{t.costs[f]}</label>
              <input
                id={`cost-${f}`}
                inputMode="decimal"
                autoComplete="off"
                value={texts[f]}
                placeholder={formatNum(standard[f], f === "washes" ? 1 : 3)}
                aria-invalid={wrong.includes(f)}
                aria-describedby={`cost-${f}-note`}
                onChange={(e) => setTexts({ ...texts, [f]: e.target.value })}
              />
              <small id={`cost-${f}-note`} className={wrong.includes(f) ? "weight-note" : "muted"}>
                {wrong.includes(f) ? t.costs.wrong : note[f]}
              </small>
              {f === "electricity" && higher != null && (
                <button type="button" className="link" onClick={() => setTexts({ ...texts, electricity: String(higher) })}>
                  {t.costs.higherTier(formatNum(higher, 3))}
                </button>
              )}
            </div>
          ))}
        </div>
        <div className="weight-actions">
          <button type="submit" className="btn primary" disabled={wrong.length > 0}>{t.costs.apply}</button>
          <button type="button" className="btn" onClick={() => { setTexts(EMPTY); onApply(NO_COSTS); }}>
            {t.costs.reset}
          </button>
        </div>
      </form>
    </section>
  );
}
