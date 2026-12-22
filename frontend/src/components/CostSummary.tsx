import { useI18n } from "../i18n";
import type { CostBreakdown } from "../types";

// The lifetime cost as a bar: the price, then the electricity and water paid over the years.
export default function CostSummary({ cost }: { cost: CostBreakdown }) {
  const { t, formatTl } = useI18n();
  const parts = [
    { id: "price", tl: cost.price_tl, text: t.detail.costPrice },
    { id: "electricity", tl: cost.years * cost.electricity_tl_per_year,
      text: t.detail.costElectricity(formatTl(cost.electricity_tl_per_year)) },
    { id: "water", tl: cost.years * cost.water_tl_per_year,
      text: t.detail.costWater(formatTl(cost.water_tl_per_year)) },
  ].filter((p) => p.tl > 0);
  return (
    <>
      <div className="cost-bar" aria-hidden="true">
        {parts.map((p) => <span key={p.id} className={`k-${p.id}`} style={{ width: `${(100 * p.tl) / cost.total_tl}%` }} />)}
      </div>
      <ul className="cost-lines">
        {parts.map((p) => (
          <li key={p.id}>
            <span className={`key k-${p.id}`} aria-hidden="true" /><span>{p.text}</span><span>{formatTl(p.tl)}</span>
          </li>
        ))}
        <li className="total"><span>{t.detail.costTotal}</span><span>{formatTl(cost.total_tl)}</span></li>
      </ul>
      {cost.custom && <p className="muted small">{t.detail.ownCosts}</p>}
    </>
  );
}
