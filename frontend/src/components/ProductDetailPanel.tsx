import { useEffect, useState } from "react";
import { api } from "../api";
import { useI18n } from "../i18n";
import type { Personal } from "../personal";
import type { Criterion, ProductDetail } from "../types";
import { shownLabel } from "../listView";
import EnergyBadge from "./EnergyBadge";

// Only http(s) addresses become links; anything else in the data is not rendered as a link.
const isWebLink = (url: string | null): url is string => !!url && /^https?:\/\//i.test(url);

interface Props {
  id: string;
  criteria: Criterion[];
  personal: Personal;
}

export default function ProductDetailPanel({ id, criteria, personal }: Props) {
  const { lang, t, formatTl, formatNum } = useI18n();
  const [p, setP] = useState<ProductDetail | null>(null);

  // Refetched on a language change: the explanation sentences come from the API in that language.
  useEffect(() => {
    let current = true;
    api.product(id, lang, personal).then((d) => current && setP(d));
    return () => {
      current = false;
    };
  }, [id, lang, personal]);

  if (!p || p.id !== id) return <aside id="product-detail" tabIndex={-1} className="panel">{t.app.loading}</aside>;

  const names = Object.fromEntries(criteria.map((c) => [c.id, c.name]));
  const one = (v: number) => v.toLocaleString(t.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const signed = (v: number) => (Math.abs(v) < 0.05 ? one(0) : `${v > 0 ? "+" : ""}${one(v)}`);
  const gap = p.breakdown.reduce((sum, line) => sum + line.impact, 0);

  return (
    <aside id="product-detail" tabIndex={-1} className="panel">
      <div className="detail-head">
        <span className={`score big ${p.label}`}>{Math.round(p.score)}</span>
        <div>
          <h2>{p.name}</h2>
          <span className={`chip ${shownLabel(p)}`}>{t.labels[shownLabel(p)]}</span>
        </div>
      </div>

      <dl className="facts">
        <div><dt>{t.detail.price}</dt><dd>{formatTl(p.price_tl)}</dd></div>
        <div><dt>{t.detail.tco(p.lifetime_years)}</dt><dd>{formatTl(p.cost?.total_tl)}</dd></div>
        <div><dt>{t.detail.annual}</dt><dd>{formatNum(p.annual_kwh)} kWh</dd></div>
        <div><dt>{t.detail.energyClass}</dt><dd><EnergyBadge value={p.energy_class} /></dd></div>
        {p.model_code && <div><dt>{t.detail.modelCode}</dt><dd>{p.model_code}</dd></div>}
      </dl>

      <p className="muted small">
        {p.cost
          ? t.detail.costParts(formatTl(p.cost.price_tl), p.cost.years, formatTl(p.cost.electricity_tl_per_year),
                               p.cost.water_tl_per_year > 0 ? formatTl(p.cost.water_tl_per_year) : null)
          : t.detail.noCost}
        {p.cost?.custom && ` ${t.detail.ownCosts}`}
      </p>

      {isWebLink(p.url) && (
        <a className="shop-link" href={p.url} target="_blank" rel="noopener noreferrer">
          {t.detail.viewInShop} ↗<span className="visually-hidden"> {t.detail.opensNewTab}</span>
        </a>
      )}

      <h3>{t.detail.why}</h3>
      <ul className="explanations">
        {p.explanations.map((e) => (
          <li key={e.criterion} className={e.direction}>
            <span className="impact">{e.impact > 0 ? "+" : ""}{formatNum(e.impact, 1)}</span>
            {e.text}
          </li>
        ))}
      </ul>

      <h3>{t.detail.criteria}</h3>
      {p.breakdown.length > 0 ? (
        <>
          <p className="muted small">{t.detail.howIntro}</p>
          <div className="table-wrap">
            <table className="breakdown">
              <thead>
                <tr>
                  <th scope="col">{t.detail.criterion}</th>
                  <th scope="col" className="num">{t.detail.value}</th>
                  <th scope="col" className="num">{t.detail.weight}</th>
                  <th scope="col" className="num">{t.detail.points}</th>
                  <th scope="col" className="num">{t.detail.vsAverage}</th>
                </tr>
              </thead>
              <tbody>
                {p.breakdown.map((line) => (
                  <tr key={line.criterion}>
                    <th scope="row">
                      {names[line.criterion] ?? line.criterion}
                      {p.imputed.includes(line.criterion) && <em className="muted"> {t.detail.noData}</em>}
                      <span className="bar" aria-hidden="true"><span style={{ width: `${line.value}%` }} /></span>
                    </th>
                    <td className="num">{formatNum(line.value)}</td>
                    <td className="num">× {t.detail.percent(formatNum(100 * line.weight))}</td>
                    <td className="num">{one(line.points)}</td>
                    <td className="num">{signed(line.impact)}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <th scope="row">{t.detail.total}</th>
                  <td /><td />
                  <td className="num">{one(p.score)}</td>
                  <td className="num">{signed(gap)}</td>
                </tr>
              </tfoot>
            </table>
          </div>
          {p.imputed.length > 0 && <p className="muted small">{t.detail.imputedNote}</p>}
          {personal.weights && <p className="muted small">{t.detail.ownWeights}</p>}
        </>
      ) : (
        <ul className="bars">
          {criteria.map((c) => (
            <li key={c.id}>
              <span>{c.name}{p.imputed.includes(c.id) && <em className="muted"> {t.detail.noData}</em>}</span>
              <span className="bar"><span style={{ width: `${p.sub_scores[c.id] ?? 0}%` }} /></span>
              <span className="num">{formatNum(p.sub_scores[c.id])}</span>
            </li>
          ))}
        </ul>
      )}

      <p className="muted small">{t.detail.footer(p.review_stats.n_reviews, p.method)}</p>
    </aside>
  );
}
