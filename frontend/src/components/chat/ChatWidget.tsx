import { useEffect, useLayoutEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { useI18n } from "../../i18n";
import { useFade, useSlide } from "../../motion";
import { summarizeSelection } from "../../selectionSummary";
import type { ProductSummary, QuickAction } from "../../types";
import ChatMessages from "./ChatMessages";
import ChatStart from "./ChatStart";
import { CloseIcon, RefreshIcon, SendIcon } from "./icons";
import LeafMark from "./LeafMark";
import { useChat, type ChatMessage } from "./useChat";

interface Props {
  category: string | null;
  categoryNames: Record<string, string>; // in the interface language, by category id
  names: Record<string, string>; // criterion names
  compareIds: string[];
  selected: ProductSummary[]; // the products of compareIds
  listed: ProductSummary[]; // the products of the page's list, with the score it shows
  weights: Record<string, number>; // the ones behind their scores
  years: number; // lifetime of the category, behind their total cost
  onOpenProduct: (id: string) => void;
  onToggleCompare: (product: ProductSummary) => void;
  onCompare: (products: ProductSummary[]) => void;
}

const FILTERS: QuickAction[] = ["under_15000", "class_a", "rating_48"];
const CHIPS: QuickAction[] = [...FILTERS, "energy", "rating", "value", "compare"];
const RECHECK_MS = 60_000;

interface View { messages: ChatMessage[]; pending: boolean }
const isStart = (v: View) => v.messages.length === 0;
const lastQuestion = (v: View) => v.messages.filter((m) => m.role === "user").pop()?.id;
// What is different between two views, and so has to fade: everything after a new question or a
// restart, else only the answer. The buttons differ between the start and a conversation.
const changes = (a: View | undefined, b: View) => ({
  feed: a !== undefined && lastQuestion(a) !== lastQuestion(b),
  answer: a !== undefined && lastQuestion(a) === lastQuestion(b),
  buttons: a !== undefined && isStart(a) !== isStart(b),
});

// The assistant (decisions 25, 30, 33): quick actions answer from our data; free questions go to the
// LLM only when the server has a key.
export default function ChatWidget(props: Props) {
  const { category, categoryNames, names, compareIds, selected, onOpenProduct, onToggleCompare, onCompare } = props;
  const { lang, t } = useI18n();
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const { messages, pending, status, loadStatus, ask, reset, showSelection } = useChat(category, lang);
  const launcher = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const feed = useRef<HTMLDivElement>(null);
  const llm = status?.state === "online";
  const offline = status?.state === "offline";
  const started = messages.length > 0;
  const present = useSlide(open, panel);
  const now = useMemo<View>(() => ({ messages, pending }), [messages, pending]);
  const { shown: view, leaving, before, settle } = useFade(now);
  useEffect(() => { if (!present) settle(); }, [present, settle]); // opened again: it only slides
  const changed = leaving ? changes(view, now) : changes(before, view);
  const fade = (part: boolean) => (!part ? "" : leaving ? "fade-out" : "fade-in");

  // The input is disabled until the status is known, so focus starts on the panel (Esc works at once)
  // and moves to the input when it opens. Not on touch screens: that would raise the keyboard.
  useEffect(() => { if (open) { loadStatus(); panel.current?.focus({ preventScroll: true }); } }, [open, loadStatus]);
  useEffect(() => {
    const untouched = document.activeElement === panel.current;
    if (open && llm && untouched && window.matchMedia("(pointer: fine)").matches) input.current?.focus({ preventScroll: true });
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
  // While open, the assistant describes or compares what is selected on the page, as it changes.
  const { weights, years } = props;
  useEffect(() => {
    if (open) showSelection(selected, { summary: summarizeSelection(selected, weights), years });
  }, [open, selected, weights, years, showSelection]);
  useLayoutEffect(() => { // the last question goes to the top, so its answer is read from the first line
    if (!open) return;
    const questions = feed.current?.querySelectorAll<HTMLElement>(".chat-question");
    const last = questions?.[questions.length - 1];
    if (last) feed.current?.scrollTo?.({ top: last.offsetTop - 16 });
  }, [open, view]);

  const close = () => { setOpen(false); launcher.current?.focus({ preventScroll: true }); };
  const restart = () => { reset(); panel.current?.focus({ preventScroll: true }); }; // its button goes away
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

  // The panel slides over the launcher, so the launcher stays where it is, out of reach while covered.
  const launch = (
    <button ref={launcher} type="button" className="chat-launcher" tabIndex={open ? -1 : undefined}
            aria-hidden={open} onClick={() => setOpen(true)}>
      <LeafMark className="on-dark" /><span>{t.chat.open}</span>
    </button>
  );
  return (
    <>
      {launch}
      {present && (
        <section id="chat-panel" ref={panel} tabIndex={-1} className={open ? "chat-panel" : "chat-panel leaving"} role="dialog" aria-labelledby="chat-title"
                 onKeyDown={(e) => e.key === "Escape" && close()}>
          <header className="chat-head">
            <LeafMark className="on-dark" />
            <div className="chat-head-text">
              <h2 id="chat-title">{t.chat.title}</h2>
              <span className={`chat-status ${status?.state ?? "checking"}`} role="status">
                <span aria-hidden="true" />
                {!status ? t.chat.checking : llm ? t.chat.online : offline ? t.chat.offline : t.chat.quickOnly}
              </span>
            </div>
            {!isStart(view) && (
              <button type="button" className={`chat-round ${fade(changed.buttons)}`} aria-label={t.chat.reset} title={t.chat.reset} onClick={restart}>
                <RefreshIcon />
              </button>
            )}
            <button type="button" className="chat-round" aria-label={t.chat.close} title={t.chat.close} onClick={close}>
              <CloseIcon />
            </button>
          </header>

          <div className="chat-feed" ref={feed} aria-live="polite">
            <div className={fade(changed.feed)}>
              {!isStart(view) ? (
                <ChatMessages messages={view.messages} answerFade={leaving ? "" : fade(changed.answer)} categoryNames={categoryNames} names={names} category={category}
                              compareIds={compareIds} listed={props.listed}
                              onOpenProduct={openProduct} onToggleCompare={onToggleCompare} onCompare={compare} />
              ) : (
                <ChatStart categoryName={(category && categoryNames[category]) || t.chat.allProducts} canAsk={llm}
                           pending={pending} onQuick={(action) => ask({ action })} onAsk={(message) => ask({ message })} />
              )}
              {view.pending && (
                <p className={`chat-reply chat-thinking ${leaving ? fade(changed.answer) : ""}`}><LeafMark className="small" />{t.chat.thinking}</p>
              )}
            </div>
          </div>

          <footer className="chat-composer">
            <div className="chat-chips" role="group" aria-label={t.chat.filters}>
              {(isStart(view) ? FILTERS : CHIPS).map((action) => (
                <button key={action} type="button"
                        className={`chat-chip ${fade(changed.buttons && !FILTERS.includes(action))}`} disabled={pending} onClick={() => ask({ action })}>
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
      )}
    </>
  );
}
