import { rankOf, winsOf, type Winners } from "../../compareDetails";
import { useI18n } from "../../i18n";
import { shownLabel } from "../../listView";
import type { ProductDetail, ProductSummary } from "../../types";

interface Props {
  items: ProductDetail[];
  listed: ProductSummary[]; // the whole category, for the rank; empty when it is not on the page
  wins: Winners;
}

export default function CompareHeads({ items, listed, wins }: Props) {
  const { t, formatTl } = useI18n();
  return (
    <ul className="compare-heads">
      {items.map((p, i) => {
        const best = winsOf(wins, i).map((id) => t.compare.metrics[id]);
        return (
          <li key={p.id}>
            <div className="compare-heads-top">
              <span className="compare-no" aria-hidden="true">{i + 1}</span>
              <strong className="compare-heads-score">{Math.round(p.score)}</strong>
            </div>
            <h3>{p.name}</h3>
            <p>
              <span className={`verdict ${shownLabel(p)}`}>{t.labels[shownLabel(p)]}</span>
              {listed.length > 0 && <span className="muted">, {t.compare.rank(rankOf(p, listed), listed.length)}</span>}
            </p>
            <p><strong>{formatTl(p.price_tl)}</strong></p>
            {best.length > 0 && <p className="small">{t.compare.bestAt} <strong className="compare-win">{best.join(", ")}</strong></p>}
          </li>
        );
      })}
    </ul>
  );
}
