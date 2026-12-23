import { useState } from "react";
import {
  bestClass, capacity, noiseDb, warrantyYears, waterPerWash, type Winners,
} from "../../compareDetails";
import { useI18n } from "../../i18n";
import type { ProductDetail } from "../../types";
import CompareGrid from "./CompareGrid";

interface Row {
  id: string;
  head: string;
  texts: (string | null)[]; // per product; null = unknown
  best?: Set<number>;
}

interface Props {
  items: ProductDetail[];
  wins: Winners;
}

export default function AllValues({ items, wins }: Props) {
  const { t, formatTl, formatNum } = useI18n();
  const [onlyDifferent, setOnlyDifferent] = useState(false);
  const number = (value: (p: ProductDetail) => number | null, unit: string) =>
    items.map((p) => { const v = value(p); return v == null ? null : `${formatNum(v, 1)} ${unit}`; });
  const washing = items.some((p) => p.category === "washing_machine");

  const rows: Row[] = [
    { id: "price", head: t.compare.price, best: wins.price, texts: items.map((p) => (p.price_tl == null ? null : formatTl(p.price_tl))) },
    { id: "total", head: t.compare.tco, best: wins.total, texts: items.map((p) => (p.cost ? formatTl(p.cost.total_tl) : null)) },
    { id: "class", head: t.compare.energyClass, best: bestClass(items), texts: items.map((p) => p.energy_class) },
    { id: "annual", head: t.detail.annual, best: wins.annual, texts: number((p) => p.annual_kwh, "kWh") },
    ...(washing ? [{ id: "water", head: t.compare.waterPerWash, best: wins.water, texts: number(waterPerWash, t.compare.litres) }] : []),
    { id: "noise", head: t.compare.noise, best: wins.noise, texts: number(noiseDb, "dB") },
    { id: "capacity", head: t.compare.capacity,
      texts: items.map((p) => { const v = capacity(p); return v == null ? null : `${formatNum(v, 1)} ${p.category === "washing_machine" ? "kg" : t.compare.litres}`; }) },
    { id: "warranty", head: t.compare.warranty, best: wins.warranty,
      texts: items.map((p) => { const v = warrantyYears(p); return v == null ? null : t.compare.years(v); }) },
    { id: "rating", head: t.compare.rating, best: wins.rating,
      texts: items.map(({ review_stats: r }) => (r.rating_avg == null ? null : t.compare.stars(formatNum(r.rating_avg, 1), formatNum(r.rating_count ?? 0)))) },
    { id: "reviews", head: t.compare.analysed, texts: items.map((p) => formatNum(p.review_stats.n_reviews)) },
  ];
  const visible = onlyDifferent ? rows.filter((r) => new Set(r.texts).size > 1) : rows;

  return (
    <section>
      <div className="compare-head">
        <h3>{t.compare.valuesTitle}</h3>
        <label className="only-different no-print">
          <input type="checkbox" checked={onlyDifferent} onChange={(e) => setOnlyDifferent(e.target.checked)} />
          {t.compare.onlyDifferent}
        </label>
      </div>
      <CompareGrid corner={t.compare.property} items={items}>
        {visible.map((r) => (
          <tr key={r.id}>
            <th scope="row">{r.head}</th>
            {r.texts.map((text, i) => (
              <td key={items[i].id} className={text == null ? "muted" : r.best?.has(i) ? "win" : undefined}>
                {text ?? t.compare.unknown}
                {text != null && r.best?.has(i) && <span className="visually-hidden"> ({t.compare.best})</span>}
              </td>
            ))}
          </tr>
        ))}
      </CompareGrid>
      <p className="muted small">{t.compare.valuesNote}</p>
    </section>
  );
}
