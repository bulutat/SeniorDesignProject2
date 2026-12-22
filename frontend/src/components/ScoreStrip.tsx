import { useI18n } from "../i18n";
import { scoreParts } from "../scoreParts";
import type { ProductSummary } from "../types";

interface Props {
  product: Pick<ProductSummary, "score" | "points" | "imputed">;
  names: Record<string, string>; // criterion names in the interface language
  size?: "tall" | "thin";
}

// The score drawn as its parts: the filled length is the score, each colour one criterion.
export default function ScoreStrip({ product, names, size }: Props) {
  const { t, formatNum } = useI18n();
  const parts = scoreParts(product.points, product.imputed);
  if (!parts.length) return null; // the score is not a weighted sum: there are no parts to show
  const text = parts
    .map((p) => `${names[p.id] ?? p.id} ${formatNum(p.points, 1)}${p.className === "c-nodata" ? ` ${t.detail.noData}` : ""}`)
    .join(", ");
  return (
    <span className={size ? `strip ${size}` : "strip"} role="img"
          aria-label={t.list.scoreParts(formatNum(product.score), text)} title={text}>
      {parts.map((p) => <span key={p.id} className={p.className} style={{ width: `${p.points}%` }} />)}
    </span>
  );
}
