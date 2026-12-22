import type { ProductSummary } from "../../types";
import { useI18n } from "../../i18n";
import { shownLabel } from "../../listView";
import EnergyBadge from "../EnergyBadge";
import { CompareIcon } from "./icons";

interface Props {
  product: ProductSummary;
  inCompare: boolean;
  onOpen: (id: string) => void;
  onToggleCompare: (id: string) => void;
}

// A product in an assistant answer. Everything on it comes from our own data, never from the LLM.
export default function ChatProductCard({ product: p, inCompare, onOpen, onToggleCompare }: Props) {
  const { t, formatTl } = useI18n();
  return (
    <article className="chat-card">
      <header className="chat-card-head">
        <div className="chat-card-title">
          <div className="chat-card-meta">
            <EnergyBadge value={p.energy_class} />
            <span className={`chip ${shownLabel(p)}`}>{t.labels[shownLabel(p)]}</span>
            <span className="chat-card-score">{Math.round(p.score)}/100</span>
          </div>
          <h3>{p.name}</h3>
        </div>
        <span className="chat-card-price">{formatTl(p.price_tl)}</span>
      </header>
      <footer className="chat-card-actions">
        <button type="button" className="chat-btn primary" onClick={() => onOpen(p.id)}>
          {t.chat.view}
        </button>
        <button type="button" className="chat-btn" aria-pressed={inCompare} onClick={() => onToggleCompare(p.id)}>
          <CompareIcon /> {inCompare ? t.chat.inCompare : t.chat.addCompare}
        </button>
      </footer>
    </article>
  );
}
