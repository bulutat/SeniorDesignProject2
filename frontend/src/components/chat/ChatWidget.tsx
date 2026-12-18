import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { useI18n } from "../../i18n";
import type { QuickAction } from "../../types";
import ChatProductCard from "./ChatProductCard";
import { useChat, type ChatMessage } from "./useChat";
import {
  BoltIcon, BotIcon, ChatIcon, CloseIcon, CompareIcon, LeafIcon, RefreshIcon, SavingsIcon, SendIcon,
  SparkIcon, StarIcon,
} from "./icons";

interface Props {
  category: string | null;
  categoryNames: Record<string, string>; // in the interface language, by category id
  compareIds: string[];
  onOpenProduct: (id: string) => void;
  onToggleCompare: (id: string) => void;
  onCompare: (ids: string[]) => void;
}

const CARDS: [QuickAction, () => ReactNode, string][] = [
  ["energy", BoltIcon, "tone-primary"], ["rating", StarIcon, "tone-tertiary"],
  ["compare", CompareIcon, "tone-secondary"], ["value", SavingsIcon, "tone-primary"],
];
const CHIPS: QuickAction[] = ["under_15000", "class_a", "rating_48"];
const RECHECK_MS = 60_000;

// Floating assistant (decision 25), after the team's Stitch design: quick actions answer from our
// data; free questions go to the LLM only when the server has a key.
export default function ChatWidget(props: Props) {
  const { category, categoryNames, compareIds, onOpenProduct, onToggleCompare, onCompare } = props;
  const { lang, t } = useI18n();
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const { messages, pending, status, loadStatus, ask, reset } = useChat(category, lang);
  const launcher = useRef<HTMLButtonElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const feedEnd = useRef<HTMLDivElement>(null);
  const llm = status?.state === "online";
  const offline = status?.state === "offline";

  useEffect(() => { if (open) { loadStatus(); input.current?.focus(); } }, [open, loadStatus]);
  useEffect(() => { // while open and offline, try again every minute so the badge recovers by itself
    if (!open || !offline) return;
    const timer = window.setInterval(loadStatus, RECHECK_MS);
    return () => window.clearInterval(timer);
  }, [open, offline, loadStatus]);
  useEffect(() => { feedEnd.current?.scrollIntoView?.({ block: "end" }); }, [messages, pending]);

  const close = () => { setOpen(false); launcher.current?.focus(); };
  // The page scrolls to what was opened (App), so the panel steps aside instead of covering it.
  const openProduct = (id: string) => { onOpenProduct(id); setOpen(false); };
  const compare = (ids: string[]) => { onCompare(ids); setOpen(false); };
  const quick = (action: QuickAction) => ask({ action });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text || !llm) return;
    setDraft("");
    ask({ message: text });
  };

  return (
    <>
      <button ref={launcher} type="button" className="chat-launcher" aria-expanded={open} aria-controls="chat-panel"
              aria-label={open ? t.chat.close : t.chat.open} onClick={() => (open ? close() : setOpen(true))}>
        {open ? <CloseIcon /> : <ChatIcon />}
      </button>
      {open && (
        <section id="chat-panel" className="chat-panel" role="dialog" aria-labelledby="chat-title"
                 onKeyDown={(e) => e.key === "Escape" && close()}>
          <header className="chat-head">
            <div className="chat-avatar"><BotIcon /></div>
            <div className="chat-head-text">
              <h2 id="chat-title">{t.chat.title}</h2>
              <div className="chat-head-sub">
                <span className={`chat-status ${status?.state ?? "checking"}`} role="status">
                  <span aria-hidden="true" />
                  {!status ? t.chat.checking : llm ? t.chat.online : offline ? t.chat.offline : t.chat.quickOnly}
                </span>
                <span>{t.chat.subtitle}</span>
              </div>
            </div>
            <button type="button" className="chat-round" aria-label={t.chat.reset} onClick={reset}><RefreshIcon /></button>
            <button type="button" className="chat-round" aria-label={t.chat.close} onClick={close}><CloseIcon /></button>
          </header>

          <div className="chat-feed" aria-live="polite">
            <Bubble>{t.chat.welcome}</Bubble>
            <section className="chat-quick" aria-label={t.chat.quickTitle}>
              <div className="chat-quick-head"><h3>{t.chat.quickTitle}</h3><span>{t.chat.quickHint}</span></div>
              <div className="chat-quick-grid">
                {CARDS.map(([action, Icon, tone]) => (
                  <button key={action} type="button" className="chat-quick-card" disabled={pending} onClick={() => quick(action)}>
                    <span className={`chat-quick-icon ${tone}`}><Icon /></span>
                    <span>{t.chat.actions[action]}</span>
                  </button>
                ))}
              </div>
            </section>
            {messages.map((m) => (
              <Message key={m.id} m={m} categoryNames={categoryNames} compareIds={compareIds}
                       onOpenProduct={openProduct} onToggleCompare={onToggleCompare} onCompare={compare} />
            ))}
            {pending && <Bubble><span className="chat-thinking">{t.chat.thinking}</span></Bubble>}
            <div ref={feedEnd} />
          </div>

          <footer className="chat-composer">
            <div className="chat-chips" aria-label={t.chat.filters}>
              {CHIPS.map((action) => (
                <button key={action} type="button" className={action === "class_a" ? "chat-chip leaf" : "chat-chip"}
                        disabled={pending} onClick={() => quick(action)}>
                  {action === "class_a" && <LeafIcon />}{t.chat.actions[action]}
                </button>
              ))}
            </div>
            <form className="chat-form" onSubmit={submit}>
              <input ref={input} value={draft} maxLength={500} disabled={!llm || pending}
                     onChange={(e) => setDraft(e.target.value)} aria-label={t.chat.placeholder}
                     placeholder={llm ? t.chat.placeholder : offline ? t.chat.placeholderOffline : t.chat.placeholderOff} />
              <button type="submit" className="chat-send" aria-label={t.chat.send} disabled={!llm || pending || !draft.trim()}>
                <SendIcon />
              </button>
            </form>
            <p className={offline ? "chat-note warn" : "chat-note"}>
              {llm ? t.chat.privacy
                : offline ? `${status?.reason ? t.chat.offlineReasons[status.reason] : t.chat.serverDown} ${t.chat.offlineNote}`
                : status?.state === "no_key" ? t.chat.offNote : ""}
            </p>
          </footer>
        </section>
      )}
    </>
  );
}

function Bubble({ children }: { children: ReactNode }) {
  return (
    <div className="chat-row">
      <div className="chat-avatar small"><SparkIcon /></div>
      <div className="chat-bubble">{children}</div>
    </div>
  );
}

interface MessageProps
  extends Pick<Props, "categoryNames" | "compareIds" | "onOpenProduct" | "onToggleCompare" | "onCompare"> {
  m: ChatMessage;
}

function Message({ m, categoryNames, compareIds, onOpenProduct, onToggleCompare, onCompare }: MessageProps) {
  const { t } = useI18n();
  if (m.role === "user") {
    const shown = m.action ? t.chat.actions[m.action] : m.text;
    return <div className="chat-row user"><div className="chat-bubble user">{shown}</div></div>;
  }
  const categoryName = (m.category && categoryNames[m.category]) || t.chat.allProducts;
  const text = m.error ? t.chat.errors[m.error]
    : m.action ? (m.products.length ? t.chat.answers[m.action](categoryName) : t.chat.none) : m.text;
  return (
    <>
      <Bubble>{text}</Bubble>
      {m.products.map((p) => (
        <ChatProductCard key={p.id} product={p} inCompare={compareIds.includes(p.id)}
                         onOpen={onOpenProduct} onToggleCompare={onToggleCompare} />
      ))}
      {m.compare && m.products.length === 2 && (
        <button type="button" className="chat-btn primary wide" onClick={() => onCompare(m.products.map((p) => p.id))}>
          <CompareIcon /> {t.chat.compareBoth}
        </button>
      )}
    </>
  );
}
