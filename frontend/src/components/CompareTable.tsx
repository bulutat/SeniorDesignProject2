import { useEffect, useState, type ReactNode } from "react";
import { ApiError, api } from "../api";
import { bestIndexes, energyRank, type Better } from "../compareBest";
import { useI18n } from "../i18n";
import type { Personal } from "../personal";
import type { Criterion, ProductDetail, ProductSummary } from "../types";
import { shownLabel } from "../listView";
import { criterionNames, inStripOrder } from "../scoreParts";
import CompareDetails from "./compare/CompareDetails";
import EnergyBadge from "./EnergyBadge";
import ScoreStrip from "./ScoreStrip";
import Unfold from "./Unfold";

interface Row {
  key: string;
  head: string;
  value: (p: ProductDetail) => number | null | undefined; // for finding the best cell
  better: Better;
  show: (p: ProductDetail) => ReactNode;
}

interface Props {
  open: boolean; // false while it closes upwards
  onFolded: () => void; // closed completely
  ids: string[];
  criteria: Criterion[];
  personal: Personal;
  products: ProductSummary[]; // the category on the page, for the detailed view
  detailed: boolean; // charts instead of the summary table
  onDetailed: (detailed: boolean) => void;
  link: string; // opens this same comparison
  onClose: () => void;
  onMissing: () => void; // a product is not in our list any more, e.g. an old shared link
}

export default function CompareTable({
  open, onFolded, ids, criteria, personal, products, detailed, onDetailed, link, onClose, onMissing,
}: Props) {
  const { lang, t, formatTl, formatNum } = useI18n();
  const [items, setItems] = useState<ProductDetail[]>([]);
  const [failed, setFailed] = useState(false);
  const [copied, setCopied] = useState<"yes" | "no" | null>(null);

  useEffect(() => {
    let current = true;
    api.compare(ids, lang, personal)
      .then((found) => {
        if (!current) return;
        setItems(found);
        setFailed(false);
      })
      .catch((e) => {
        if (!current) return;
        setFailed(true);
        if (e instanceof ApiError && e.status === 404) onMissing();
      });
    return () => {
      current = false;
    };
  }, [ids, lang, personal, onMissing]);
  useEffect(() => setCopied(null), [link]);
  const nothingToFold = failed || !items.length;
  useEffect(() => { if (!open && nothingToFold) onFolded(); }, [open, nothingToFold, onFolded]);

  if (failed) return <p className="error">{t.compare.failed}</p>;
  if (!items.length) return null;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(link);
      setCopied("yes");
    } catch {
      setCopied("no"); // no clipboard access: show the link instead
    }
  };

  // Washes and water matter only for washing machines; a refrigerator's cost ignores them.
  const used = (["electricity", "water", "washes"] as const).filter(
    (k) => personal.costs[k] != null && (k === "electricity" || items[0].category === "washing_machine"));
  const ownValues = used.map((k) => `${t.costs[k]}: ${formatNum(personal.costs[k], 3)}`).join(" · ");

  const names = criterionNames(criteria);
  const rows: Row[] = [
    { key: "score", head: t.compare.score, value: (p) => p.score, better: "higher",
      show: (p) => (
        <>
          <strong className="compare-score">{Math.round(p.score)}</strong>{t.labels[shownLabel(p)]}
          <ScoreStrip product={p} names={names} size="thin" />
        </>
      ) },
    { key: "price", head: t.compare.price, value: (p) => p.price_tl, better: "lower",
      show: (p) => formatTl(p.price_tl) },
    { key: "tco", head: t.compare.tco, value: (p) => p.cost?.total_tl, better: "lower",
      show: (p) => formatTl(p.cost?.total_tl) },
    { key: "kwh", head: t.compare.kwh, value: (p) => p.annual_kwh, better: "lower",
      show: (p) => formatNum(p.annual_kwh) },
    { key: "energy", head: t.compare.energyClass, value: (p) => energyRank(p.energy_class),
      better: "lower", show: (p) => <EnergyBadge value={p.energy_class} /> },
    // Values filled with the category median are not the product's own data: they never win.
    ...inStripOrder(criteria, (c) => c.id).map((c): Row => ({
      key: c.id, head: c.name, better: "higher",
      value: (p) => (p.imputed.includes(c.id) ? null : p.sub_scores[c.id]),
      show: (p) => <>{formatNum(p.sub_scores[c.id])}{p.imputed.includes(c.id) && <em className="muted small"> {t.detail.noData}</em>}</>,
    })),
  ];

  return (
    <Unfold open={open} onFolded={onFolded}>
      <section id="compare-table" tabIndex={-1} className="compare">
        <div className="compare-head">
          <h2>{t.compare.title}</h2>
          <div className="compare-actions no-print">
            <div className="view-switch" role="group" aria-label={t.compare.view}>
              <button type="button" aria-pressed={!detailed} onClick={() => onDetailed(false)}>{t.compare.summary}</button>
              <button type="button" aria-pressed={detailed} onClick={() => onDetailed(true)}>{t.compare.detailed}</button>
            </div>
            <button type="button" className="btn" onClick={copy}>{t.compare.copyLink}</button>
            <button type="button" className="btn" onClick={() => window.print()}>{t.compare.savePdf}</button>
            <button type="button" className="btn" onClick={onClose}>{t.compare.close}</button>
          </div>
        </div>
        <div className="small no-print" role="status">
          {copied === "yes" && t.compare.copied}
          {copied === "no" && (
            <label>
              {t.compare.copyFailed}
              <input className="share-link" readOnly value={link} onFocus={(e) => e.target.select()} />
            </label>
          )}
        </div>
        <p className="print-only small">GreenChoice · {new Date().toLocaleDateString(t.locale)}</p>
        {detailed ? <CompareDetails items={items} criteria={criteria} products={products} /> : (
          <div className="panel compare-summary">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th />
                    {items.map((p) => <th key={p.id}>{p.name}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const best = bestIndexes(items.map(r.value), r.better);
                    return (
                      <tr key={r.key}>
                        <th>{r.head}</th>
                        {items.map((p, i) => (
                          <td key={p.id} className={best.has(i) ? "best" : undefined}>
                            {r.show(p)}
                            {best.has(i) && <span className="visually-hidden"> ({t.compare.best})</span>}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="compare-legend muted small"><span className="best-dot" aria-hidden="true" /> {t.compare.legend}</p>
          </div>
        )}
        {personal.weights && <p className="muted small">{t.detail.ownWeights}</p>}
        {items.some((p) => p.cost?.custom) && <p className="muted small">{t.detail.ownCosts} {ownValues}</p>}
      </section>
    </Unfold>
  );
}
