import { useI18n } from "../i18n";
import { criterionClass, inStripOrder } from "../scoreParts";
import type { ProductDetail } from "../types";

interface Props {
  product: ProductDetail;
  names: Record<string, string>;
}

// The score calculation (decision 31): value x weight = points, against the category average.
// "13.4 / 25" is the points earned out of the most this criterion can give (its weight).
export default function ScoreTable({ product: p, names }: Props) {
  const { t, formatNum } = useI18n();
  const one = (v: number) => v.toLocaleString(t.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const signed = (v: number) => (Math.abs(v) < 0.05 ? one(0) : `${v > 0 ? "+" : ""}${one(v)}`);
  const gap = p.breakdown.reduce((sum, line) => sum + line.impact, 0);
  return (
    <div className="table-wrap">
      <table className="breakdown">
        <thead>
          <tr>
            <th scope="col">{t.detail.criterion}</th>
            <th scope="col" className="num">{t.detail.value}</th>
            <th scope="col" className="num">{t.detail.points}</th>
            <th scope="col" className="num">{t.detail.vsAverage}</th>
          </tr>
        </thead>
        <tbody>
          {inStripOrder(p.breakdown, (line) => line.criterion).map((line) => {
            const noData = p.imputed.includes(line.criterion);
            return (
              <tr key={line.criterion}>
                <th scope="row">
                  <span className="with-key">
                    <span className={`key ${noData ? "c-nodata" : criterionClass(line.criterion)}`} aria-hidden="true" />
                    <span>{names[line.criterion] ?? line.criterion}{noData && <em className="muted"> {t.detail.noData}</em>}</span>
                  </span>
                </th>
                <td className="num">{formatNum(line.value)}</td>
                <td className="num"><strong>{one(line.points)}</strong> <span className="muted">/ {formatNum(100 * line.weight, 1)}</span></td>
                <td className="num">{signed(line.impact)}</td>
              </tr>
            );
          })}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">{t.detail.total}</th>
            <td />
            <td className="num">{one(p.score)} / 100</td>
            <td className="num">{signed(gap)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
