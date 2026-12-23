import { costBars, shortName } from "../../compareDetails";
import { useI18n } from "../../i18n";
import type { ProductDetail } from "../../types";
import Panel from "./Panel";

// What each product costs over its lifetime, all bars on one scale.
export default function CostBars({ items }: { items: ProductDetail[] }) {
  const { t, formatTl } = useI18n();
  const { bars, longest, unknown } = costBars(items);
  const keys = ([["price", t.detail.costPrice], ["electricity", t.compare.electricity], ["water", t.compare.water]] as const)
    .filter(([id]) => bars.some((b) => b[id] > 0));
  return (
    <Panel title={t.detail.costTitle(items[0].lifetime_years)} intro={t.compare.costIntro}>
      <ul className="chart-keys">
        {keys.map(([id, text]) => <li key={id}><span className={`key k-${id}`} aria-hidden="true" />{text}</li>)}
      </ul>
      <ul className="cost-bars">
        {bars.map((b, i) => (
          <li key={items[i].id}>
            <div className="cost-bars-text">
              <span>{shortName(items[i], i)}</span>
              <span>
                <strong>{b.total == null ? t.list.noCost : formatTl(b.total)}</strong>
                {b.total == null && <span className="muted">, {t.compare.priceOnly(formatTl(items[i].price_tl))}</span>}
                {b.aboveLowest != null && (
                  <span className="muted">, {b.aboveLowest > 0 ? t.compare.more(formatTl(b.aboveLowest)) : t.compare.lowest}</span>
                )}
              </span>
            </div>
            <div className="cost-bars-bar" aria-hidden="true">
              {keys.filter(([id]) => b[id] > 0).map(([id]) => (
                <span key={id} className={`k-${id}`} style={{ width: `${(100 * b[id]) / longest}%` }} />
              ))}
            </div>
            {b.total != null && (
              <span className="visually-hidden">{keys.map(([id, text]) => `${text} ${formatTl(b[id])}`).join(", ")}</span>
            )}
          </li>
        ))}
      </ul>
      {unknown && <p className="muted small">{t.compare.unknownCost}</p>}
    </Panel>
  );
}
