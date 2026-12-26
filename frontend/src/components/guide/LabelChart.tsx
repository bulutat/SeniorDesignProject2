// Who gets which label: the scores of the open category, one column per score range.
import { MIN_REVIEWS } from "../../coverage";
import { useI18n } from "../../i18n";
import { shownLabel, type ShownLabel } from "../../listView";
import { scoreBands, type ScoreBands } from "../../scoreBands";
import type { Category, ProductSummary } from "../../types";

// Same value as label_shares in config/categories.yaml; update both together.
const SHARE_PERCENT = 25;
// From the bottom of a column; the pills below use the same order from the top.
const STACK: ShownLabel[] = ["recommended", "neutral", "not_recommended", "low_data"];
const PILL: Record<ShownLabel, string> = {
  recommended: "green", neutral: "amber", not_recommended: "red", low_data: "grey",
};

function Columns({ bands }: { bands: ScoreBands }) {
  const { t, formatNum } = useI18n();
  const tallest = Math.max(...bands.columns.map((c) => c.total));
  const at = (score: number) => (bands.high > bands.low ? ((score - bands.low) / (bands.high - bands.low)) * 100 : 50);
  const limits = [bands.notRecommendedTo, bands.recommendedFrom].filter((v): v is number => v !== null);
  return (
    <div className="label-chart" role="img" aria-label={t.guide.reading.chartAlt}>
      <div className="label-plot">
        {bands.columns.map((column) => (
          <span key={column.from} className="label-column"
                title={`${formatNum(column.from, 1)}+: ${STACK.filter((l) => column.counts[l])
                  .map((l) => `${column.counts[l]} ${t.labels[l]}`).join(", ")}`}>
            {STACK.filter((label) => column.counts[label]).map((label) => (
              <span key={label} className={`label-part ${label}`} style={{ height: `${(column.counts[label] / tallest) * 100}%` }} />
            ))}
          </span>
        ))}
        {limits.map((score) => <span key={score} className="label-limit" style={{ left: `${at(score)}%` }} />)}
      </div>
      <div className="label-axis">
        <span>{formatNum(bands.low, 1)}</span>
        <span>{t.guide.reading.axis}</span>
        <span>{formatNum(bands.high, 1)}</span>
      </div>
    </div>
  );
}

export default function LabelChart({ category, products }: { category: Category; products: ProductSummary[] }) {
  const { t, formatNum } = useI18n();
  const r = t.guide.reading;
  const bands = scoreBands(products.filter((p) => p.category === category.id)
    .map((p) => ({ score: p.score, label: shownLabel(p) })));
  const total = bands ? Object.values(bands.counts).reduce((a, b) => a + b, 0) : 0;
  const limit: Partial<Record<ShownLabel, string>> = {};
  if (bands?.recommendedFrom != null) limit.recommended = r.from(formatNum(bands.recommendedFrom, 1));
  if (bands?.notRecommendedTo != null) limit.not_recommended = r.upTo(formatNum(bands.notRecommendedTo, 1));
  const rules: Record<ShownLabel, string> = {
    recommended: r.recommendedRange(SHARE_PERCENT),
    neutral: r.neutralRange,
    not_recommended: r.notRecommendedRange(SHARE_PERCENT),
    low_data: r.lowDataRange(MIN_REVIEWS),
  };
  return (
    <>
      <p>{bands ? r.labelsText(total, category.name) : r.labelsRule}</p>
      {bands && <Columns bands={bands} />}
      <ul className="guide-labels">
        {STACK.map((label) => (
          <li key={label}>
            <span className={`guide-pill ${PILL[label]}`}>{t.labels[label]}</span>
            {bands && <strong className="label-count">{bands.counts[label]}</strong>}
            <span className="label-rule">
              {limit[label] && <b>{limit[label]}</b>}
              {rules[label]}
            </span>
          </li>
        ))}
      </ul>
      <p className="label-note">{r.lowDataNote}</p>
    </>
  );
}
