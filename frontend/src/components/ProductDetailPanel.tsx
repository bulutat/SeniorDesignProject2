import { forwardRef, useEffect, useState } from "react";
import { api } from "../api";
import { useI18n } from "../i18n";
import type { Personal } from "../personal";
import type { ProductDetail } from "../types";
import { shownLabel } from "../listView";
import CostSummary from "./CostSummary";
import EnergyBadge from "./EnergyBadge";
import ScoreStrip from "./ScoreStrip";
import ScoreTable from "./ScoreTable";

// Only http(s) addresses become links; anything else in the data is not rendered as a link.
const isWebLink = (url: string | null): url is string => !!url && /^https?:\/\//i.test(url);

interface Props {
  id: string;
  names: Record<string, string>;
  personal: Personal;
  leaving: boolean; // fades out before the next product or the introduction appears
  onClose: () => void;
  onOpen: (id: string) => void;
}

// The page gives it a key, so another product is a new panel that starts at the top and fades in.
const ProductDetailPanel = forwardRef<HTMLElement, Props>(function ProductDetailPanel(
  { id, names, personal, leaving, onClose, onOpen }, ref,
) {
  const { lang, t, formatTl, formatNum } = useI18n();
  const [p, setP] = useState<ProductDetail | null>(null);
  const [failed, setFailed] = useState(false);

  // Refetched on a language change: the explanation sentences come from the API in that language.
  useEffect(() => {
    let current = true;
    setFailed(false);
    api.product(id, lang, personal).then((d) => current && setP(d)).catch(() => current && setFailed(true));
    return () => {
      current = false;
    };
  }, [id, lang, personal]);

  const ready = p && p.id === id ? p : null;
  return (
    // No id while leaving: the chat scrolls to and focuses the panel that stays.
    <aside id={leaving ? undefined : "product-detail"} ref={ref} tabIndex={-1}
           className={leaving ? "detail leaving" : "detail"}
           onKeyDown={(e) => e.key === "Escape" && onClose()}>
      <div className="detail-bar">
        <span>{t.detail.title}</span>
        <button type="button" className="btn detail-close" onClick={onClose}>{t.detail.close}</button>
      </div>
      {failed ? <p className="error">{t.detail.failed}</p> : !ready ? <p>{t.app.loading}</p> : (
        <>
          <div className="detail-head">
            <h2>{ready.name}</h2>
            <span className="detail-score">{Math.round(ready.score)}</span>
          </div>
          <ScoreStrip product={ready} names={names} size="tall" />
          <p>
            <span className={`verdict ${shownLabel(ready)}`}>{t.labels[shownLabel(ready)]}</span>
            {ready.low_data && <span className="muted">, {t.list.reviews(ready.n_reviews)}</span>}
          </p>

          <dl className="facts">
            {ready.other_listings.length > 0 && <div><dt>{t.detail.shop}</dt><dd>{ready.shop}</dd></div>}
            <div><dt>{t.detail.price}</dt><dd>{formatTl(ready.price_tl)}</dd></div>
            <div><dt>{t.detail.annual}</dt><dd>{ready.annual_kwh == null ? "—" : `${formatNum(ready.annual_kwh)} kWh`}</dd></div>
            <div><dt>{t.detail.energyClass}</dt><dd><EnergyBadge value={ready.energy_class} /></dd></div>
            {ready.model_code && <div><dt>{t.detail.modelCode}</dt><dd>{ready.model_code}</dd></div>}
          </dl>

          {ready.other_listings.length > 0 && (
            <>
              <h3>{t.detail.otherTitle}</h3>
              <ul className="other-listings">
                {ready.other_listings.map((o) => (
                  <li key={o.id}>
                    <button type="button" onClick={() => onOpen(o.id)}>
                      <strong>{o.shop}</strong>
                      <span>{formatTl(o.price_tl)}</span>
                      <span>{t.detail.otherScore(Math.round(o.score))}</span>
                      <span className={`verdict ${shownLabel(o)}`}>{t.labels[shownLabel(o)]}</span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="muted small">{t.detail.otherNote}</p>
            </>
          )}

          {ready.explanations.length > 0 && (
            <>
              <h3>{t.detail.why}</h3>
              <ul className="explanations">
                {ready.explanations.map((e) => (
                  <li key={e.criterion} className={e.direction}>
                    <span className="impact">{e.impact > 0 ? "+" : ""}{formatNum(e.impact, 1)}</span>
                    <span>{e.text}</span>
                  </li>
                ))}
              </ul>
            </>
          )}

          <h3>{t.detail.costTitle(ready.lifetime_years)}</h3>
          {ready.cost ? <CostSummary cost={ready.cost} /> : <p>{t.detail.noCost}</p>}

          {ready.breakdown.length > 0 && (
            <>
              <h3>{t.detail.criteria}</h3>
              <p className="muted small">{t.detail.howIntro}</p>
              <ScoreTable product={ready} names={names} />
              {ready.imputed.length > 0 && <p className="muted small">{t.detail.imputedNote}</p>}
              {personal.weights && <p className="muted small note">{t.detail.ownWeights}</p>}
            </>
          )}

          {isWebLink(ready.url) && (
            <a className="shop-link" href={ready.url} target="_blank" rel="noopener noreferrer">
              {t.detail.viewInShop}<span className="visually-hidden"> {t.detail.opensNewTab}</span>
            </a>
          )}
          <p className="muted small">{t.detail.footer(ready.review_stats.n_reviews, ready.method)}</p>
        </>
      )}
    </aside>
  );
});

export default ProductDetailPanel;
