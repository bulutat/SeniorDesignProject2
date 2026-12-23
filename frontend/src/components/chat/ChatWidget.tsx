import { useEffect, useRef, useState, type FormEvent } from "react";
import { useI18n } from "../../i18n";
import type { ProductSummary, QuickAction } from "../../types";
import ChatMessages from "./ChatMessages";
import ChatStart from "./ChatStart";
import { ChatIcon, CloseIcon, RefreshIcon, SendIcon } from "./icons";
import { useChat } from "./useChat";

interface Props {
  category: string | null;
  categoryNames: Record<string, string>; // in the interface language, by category id
  names: Record<string, string>; // criterion names
  compareIds: string[];
  onOpenProduct: (id: string) => void;
  onToggleCompare: (product: ProductSummary) => void;
  onCompare: (products: ProductSummary[]) => void;
}

const FILTERS: QuickAction[] = ["under_15000", "class_a", "rating_48"];
const CHIPS: QuickAction[] = [...FILTERS, "energy", "rating", "value", "compare"];
const RECHECK_MS = 60_000;

// The assistant (decisions 25, 30, 33): quick actions answer from our data; free questions go to the
// LLM only when the server has a key.
export default function ChatWidget(props: Props) {
  const { category, categoryNames, names, compareIds, onOpenProduct, onToggleCompare, onCompare } = props;
  const { lang, t } = useI18n();
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const { messages, pending, status, loadStatus, ask, reset } = useChat(category, lang);
  const launcher = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const feed = useRef<HTMLDivElement>(null);
  const llm = status?.state === "online";
  const offline = status?.state === "offline";
  const started = messages.length > 0;

  // The input is disabled until the status is known, so focus starts on the panel (Esc works at once)
  // and moves to the input when it opens. Not on touch screens: that would raise the keyboard.
  useEffect(() => { if (open) { loadStatus(); panel.current?.focus(); } }, [open, loadStatus]);
  useEffect(() => {
    const untouched = document.activeElement === panel.current;
    if (open && llm && untouched && window.matchMedia("(pointer: fine)").matches) input.current?.focus();
  }, [open, llm]);
  // Asking removes or disables the control that had the focus. Keep the focus in the panel, so Esc
  // works, and return it to the input with the answer, so the next question can be typed at once.
  useEffect(() => {
    const active = document.activeElement;
    const lost = active === document.body || active === panel.current || active?.matches(":disabled");
    if (!open || !started || !lost) return;
    const typing = llm && !pending && window.matchMedia("(pointer: fine)").matches;
    (typing ? input.current : panel.current)?.focus({ preventScroll: true });
  }, [open, started, pending, llm]);
  useEffect(() => { // while open and offline, try again every minute so the badge recovers by itself
    if (!open || !offline) return;
    const timer = window.setInterval(loadStatus, RECHECK_MS);
    return () => window.clearInterval(timer);
  }, [open, offline, loadStatus]);
  useEffect(() => { // the last question goes to the top, so its answer is read from the first line
    const questions = feed.current?.querySelectorAll<HTMLElement>(".chat-question");
    const last = questions?.[questions.length - 1];
    if (last) feed.current?.scrollTo?.({ top: last.offsetTop - 16 });
  }, [open, messages, pending]);

  // The launcher is on the page only while the panel is closed, so focus returns after it is back.
  const close = () => { setOpen(false); window.setTimeout(() => launcher.current?.focus()); };
  // The page scrolls to what was opened (App), so the panel steps aside instead of covering it.
  const openProduct = (id: string) => { onOpenProduct(id); setOpen(false); };
  const compare = (products: ProductSummary[]) => { onCompare(products); setOpen(false); };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text || !llm) return;
    setDraft("");
    ask({ message: text });
  };

  if (!open) {
    return (
      <button ref={launcher} type="button" className="chat-launcher" onClick={() => setOpen(true)}>
        <ChatIcon /><span>{t.chat.open}</span>
      </button>
    );
  }
  return (
    <section id="chat-panel" ref={panel} tabIndex={-1} className="chat-panel" role="dialog" aria-labelledby="chat-title"
             onKeyDown={(e) => e.key === "Escape" && close()}>
      <header className="chat-head">
        <div className="chat-head-text">
          <h2 id="chat-title">{t.chat.title}</h2>
          <span className={`chat-status ${status?.state ?? "checking"}`} role="status">
            <span aria-hidden="true" />
            {!status ? t.chat.checking : llm ? t.chat.online : offline ? t.chat.offline : t.chat.quickOnly}
          </span>
        </div>
        {started && (
          <button type="button" className="chat-round" aria-label={t.chat.reset} title={t.chat.reset} onClick={reset}>
            <RefreshIcon />
          </button>
        )}
        <button type="button" className="chat-round" aria-label={t.chat.close} title={t.chat.close} onClick={close}>
          <CloseIcon />
        </button>
      </header>

      <div className="chat-feed" ref={feed} aria-live="polite">
        {started ? (
          <ChatMessages messages={messages} categoryNames={categoryNames} names={names} category={category}
                        compareIds={compareIds}
                        onOpenProduct={openProduct} onToggleCompare={onToggleCompare} onCompare={compare} />
        ) : (
          <ChatStart categoryName={(category && categoryNames[category]) || t.chat.allProducts} canAsk={llm}
                     pending={pending} onQuick={(action) => ask({ action })} onAsk={(message) => ask({ message })} />
        )}
        {pending && <p className="chat-reply chat-thinking">{t.chat.thinking}</p>}
      </div>

      <footer className="chat-composer">
        <div className="chat-chips" role="group" aria-label={t.chat.filters}>
          {(started ? CHIPS : FILTERS).map((action) => (
            <button key={action} type="button" className="chat-chip" disabled={pending} onClick={() => ask({ action })}>
              {t.chat.actions[action]}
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
  );
}
