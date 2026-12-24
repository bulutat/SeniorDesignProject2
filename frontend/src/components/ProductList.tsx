import { memo } from "react";
import type { ProductSummary } from "../types";
import { useI18n } from "../i18n";
import { shownLabel } from "../listView";
import { MAX_COMPARE } from "../personal";
import EnergyBadge from "./EnergyBadge";
import ScoreStrip from "./ScoreStrip";

interface Props {
  products: ProductSummary[];
  names: Record<string, string>;
  years: number; // the category's lifetime, for the total cost
  selected: string | null;
  compareIds: string[];
  onSelect: (id: string) => void;
  onToggleCompare: (id: string) => void;
}

// The label is shown from its id (not label_text), so switching language needs no refetch.
// memo: drawing 200 products again takes about 0.1 s, so only when something in the list changed.
export default memo(function ProductList(props: Props) {
  const { products, names, years, selected, compareIds, onSelect, onToggleCompare } = props;
  const { t, formatTl } = useI18n();
  return (
    <ul className="product-list">
      {products.map((p) => (
        <li key={p.id} className={p.id === selected ? "product selected" : "product"}>
          <label className="compare-toggle">
            <input
              id={`compare-${p.id}`}
              type="checkbox"
              checked={compareIds.includes(p.id)}
              disabled={compareIds.length >= MAX_COMPARE && !compareIds.includes(p.id)}
              onChange={() => onToggleCompare(p.id)}
            />
            <span className="visually-hidden">{t.list.compare}: {p.name}</span>
          </label>
          <button type="button" className="product-main" onClick={() => onSelect(p.id)}>
            <strong>{p.name}</strong>
            <span>
              <span className={`verdict ${shownLabel(p)}`}>{t.labels[shownLabel(p)]}</span>, {t.list.reviews(p.n_reviews)}
            </span>
          </button>
          <span className="product-score">{Math.round(p.score)}</span>
          <ScoreStrip product={p} names={names} />
          <span className="product-cost">
            <strong>{formatTl(p.price_tl)}</strong>
            <span>{p.total_cost_tl == null ? t.list.noCost : t.list.overYears(years, formatTl(p.total_cost_tl))}</span>
          </span>
          <EnergyBadge value={p.energy_class} />
        </li>
      ))}
    </ul>
  );
});
