import { useEffect, useRef, useState, type PointerEvent } from "react";
import { shortName } from "../../compareDetails";
import { useI18n } from "../../i18n";
import { nearest, niceScale, placeLabels, priced, type Dot } from "../../priceScore";
import type { ProductDetail, ProductSummary } from "../../types";

const HEIGHT = 290; // px, as in styles/compare.css
const REACH = 24; // px around the pointer in which a dot is found
const LETTER = 8.2; // px, a generous average for the label's font

interface Props {
  items: ProductDetail[];
  listed: ProductSummary[]; // the whole category
}

// Price against score for the whole category, with the compared products marked.
export default function PriceScoreChart({ items, listed }: Props) {
  const { t, formatTl, formatNum } = useI18n();
  const plot = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [over, setOver] = useState<string | null>(null);

  useEffect(() => {
    if (!plot.current) return;
    const watch = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    watch.observe(plot.current);
    return () => watch.disconnect();
  }, []);

  const picked = priced(items);
  const pickedIds = new Set(picked.map((p) => p.id));
  const all = [...priced(listed).filter((p) => !pickedIds.has(p.id)), ...picked]; // the compared ones on top
  const x = niceScale(all.map((p) => p.price_tl));
  const y = niceScale(all.map((p) => p.score));
  const place = (p: { id: string; price_tl: number; score: number }): Dot =>
    ({ id: p.id, x: x.at(p.price_tl) * width, y: (1 - y.at(p.score)) * HEIGHT });
  const dots = all.map(place);
  const labels = picked.map((p) => {
    const text = shortName(p, items.findIndex((item) => item.id === p.id));
    return { ...place(p), text, width: text.length * LETTER + 6 };
  });
  const spots = placeLabels(labels, width, HEIGHT);

  // Drawn in percent, so that the chart stays right when printing changes its width.
  const across = (px: number) => `${(100 * px) / width}%`;
  const down = (px: number) => `${(100 * px) / HEIGHT}%`;

  const find = (e: PointerEvent<HTMLDivElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    setOver(nearest(dots, e.clientX - box.left, e.clientY - box.top, REACH));
  };
  const shown = all.find((p) => p.id === over);
  const text = picked.map((p) => `${p.name}: ${formatTl(p.price_tl)}, ${formatNum(p.score)}`).join(". ");

  return (
    <section>
      <h3>{t.compare.chartTitle}</h3>
      <p className="muted small">{t.compare.chartIntro(listed.length)}</p>
      <div className="plot-frame">
        <div ref={plot} className="plot" role="img" aria-label={`${t.compare.chartTitle}. ${text}`}
             onPointerMove={find} onPointerDown={find} onPointerLeave={() => setOver(null)}>
          {y.ticks.map((v) => (
            <span key={v} className="plot-row" style={{ bottom: `${100 * y.at(v)}%` }}><i>{formatNum(v)}</i></span>
          ))}
          {x.ticks.map((v) => <span key={v} className="plot-col" style={{ left: `${100 * x.at(v)}%` }}>{formatNum(v)}</span>)}
          {width > 0 && (
            <>
              <svg className="plot-lines" aria-hidden="true">
                {spots.map((s, i) => s.line && (
                  <line key={s.id} x1={across(labels[i].x)} y1={down(labels[i].y)} x2={across(s.line.x)} y2={down(s.line.y)} />
                ))}
              </svg>
              {dots.map((d) => (
                <span key={d.id} style={{ left: across(d.x), top: down(d.y) }}
                      className={`plot-dot${pickedIds.has(d.id) ? " picked" : ""}${d.id === over ? " over" : ""}`} />
              ))}
              {spots.map((s, i) => <span key={s.id} className="plot-label" style={{ left: across(s.left), top: down(s.top) }}>{labels[i].text}</span>)}
            </>
          )}
        </div>
        <span className="plot-axis">{t.compare.priceAxis}</span>
      </div>
      <p className="plot-note small no-print" aria-hidden="true">
        {shown ? <><strong>{shown.name}</strong>, {formatTl(shown.price_tl)}, {t.compare.scoreOf(formatNum(shown.score))}</> : t.compare.chartHint}
      </p>
    </section>
  );
}
