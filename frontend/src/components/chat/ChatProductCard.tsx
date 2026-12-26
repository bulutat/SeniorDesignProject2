import type { ReactNode } from "react";
import type { ProductSummary } from "../../types";
import { useI18n } from "../../i18n";
import { shownLabel } from "../../listView";
import { useFade } from "../../motion";
import EnergyBadge from "../EnergyBadge";
import ScoreStrip from "../ScoreStrip";

interface Props {
  product: ProductSummary;
  names: Record<string, string>; // criterion names
  inCompare: boolean;
  full: boolean; // no room for another product in the comparison
  onOpen: (id: string) => void;
  onToggleCompare: (product: ProductSummary) => void;
  children?: ReactNode; // further facts, shown above the buttons
}

// A product in an assistant answer. Everything on it comes from our own data, never from the LLM.
export default function ChatProductCard({ product: p, names, inCompare, full, onOpen, onToggleCompare, children }: Props) {
  const { t, formatTl } = useI18n();
  const added = useFade(inCompare);
  const fade = added.leaving ? "fade-out" : added.before !== undefined ? "fade-in" : "";
  return (
    <li className="chat-product">
      <div className="chat-product-head">
        <h3>{p.name}</h3>
        <span>{Math.round(p.score)}</span>
      </div>
      <ScoreStrip product={p} names={names} size="thin" />
      <div className="chat-product-facts">
        <strong>{formatTl(p.price_tl)}</strong>
        <EnergyBadge value={p.energy_class} />
        <span className={`verdict ${shownLabel(p)}`}>{t.labels[shownLabel(p)]}</span>
      </div>
      {children}
      <div className="chat-product-actions">
        <button type="button" className="btn primary" onClick={() => onOpen(p.id)}>{t.chat.view}</button>
        <button type="button" className={`btn ${added.shown ? "on" : ""} ${fade}`} aria-pressed={inCompare} disabled={full && !inCompare}
                onClick={() => onToggleCompare(p)}>
          {added.shown ? t.chat.inCompare : t.chat.addCompare}
        </button>
      </div>
    </li>
  );
}
