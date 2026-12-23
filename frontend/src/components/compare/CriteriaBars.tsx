import { bestIndexes } from "../../compareBest";
import { categoryAverage } from "../../compareDetails";
import { useI18n } from "../../i18n";
import { criterionClass, inStripOrder } from "../../scoreParts";
import type { Criterion, ProductDetail } from "../../types";
import CompareGrid from "./CompareGrid";

interface Props {
  items: ProductDetail[];
  criteria: Criterion[];
}

// Every criterion's value (0-100) as a bar, with the category's average as a mark on it.
export default function CriteriaBars({ items, criteria }: Props) {
  const { t, formatNum } = useI18n();
  return (
    <section>
      <h3>{t.compare.criteriaTitle}</h3>
      <p className="muted">{t.compare.criteriaIntro}</p>
      <CompareGrid corner={t.compare.criterion} items={items}>
        {inStripOrder(criteria, (c) => c.id).map((c) => {
          const missing = (p: ProductDetail) => p.imputed.includes(c.id);
          const best = bestIndexes(items.map((p) => (missing(p) ? null : Math.round(p.sub_scores[c.id]))), "higher");
          // The weight in use, as the user's own importance levels change it; not shown when the
          // products are of different categories and so have different weights.
          const weights = new Set(items.map((p) => p.breakdown.find((l) => l.criterion === c.id)?.weight));
          const weight = weights.size === 1 ? [...weights][0] : null;
          return (
            <tr key={c.id}>
              <th scope="row">
                <span className="with-key">
                  <span className={`key ${criterionClass(c.id)}`} aria-hidden="true" />
                  <span>{c.name}{weight != null && <>{" "}<span className="muted nowrap">{t.compare.weight(formatNum(100 * weight))}</span></>}</span>
                </span>
              </th>
              {items.map((p, i) => {
                const average = categoryAverage(p, c.id);
                return (
                  <td key={p.id} className={best.has(i) ? "win" : undefined}>
                    <span className="value-bar">
                      <span className="value-track" aria-hidden="true">
                        <span className={missing(p) ? "c-nodata" : criterionClass(c.id)} style={{ width: `${p.sub_scores[c.id]}%` }} />
                        {average != null && <i style={{ left: `${average}%` }} />}
                      </span>
                      <span className="value-text">{formatNum(p.sub_scores[c.id])}</span>
                    </span>
                    {missing(p) && <span className="visually-hidden"> {t.detail.noData}</span>}
                    {best.has(i) && <span className="visually-hidden"> ({t.compare.best})</span>}
                  </td>
                );
              })}
            </tr>
          );
        })}
      </CompareGrid>
    </section>
  );
}
