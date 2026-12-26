import { useCallback, useRef, useState } from "react";
import { ApiError, api } from "../../api";
import type { Lang } from "../../i18n";
import type { ChatStatus, ProductSummary, QuickAction } from "../../types";

export type ErrorKey = "busy" | "timeout" | "off" | "failed";

// Quick actions keep their action and category id, so their text follows the interface language.
export type ChatMessage =
  | { id: number; role: "user"; action: QuickAction | null; text: string }
  | { id: number; role: "assistant"; action: QuickAction | null; category: string | null; text: string | null;
      products: ProductSummary[]; compare: boolean; error: ErrorKey | null };

const errorKey = (e: unknown): ErrorKey => {
  if (!(e instanceof ApiError)) return "failed";
  return e.status === 429 ? "busy" : e.status === 504 ? "timeout" : e.status === 503 ? "off" : "failed";
};

export function useChat(category: string | null, lang: Lang) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState<ChatStatus | null>(null);
  const nextId = useRef(1);
  const conversation = useRef(0); // goes up when the chat is cleared: older answers are then dropped

  // The server caches Google's answer (a few minutes when online, a minute when not), so asking often is cheap.
  const loadStatus = useCallback(() => {
    api.chatStatus().then(setStatus)
      .catch(() => setStatus({ state: "offline", reason: null, model: null })); // our own API is down
  }, []);

  const ask = useCallback(
    async (question: { action: QuickAction } | { message: string }) => {
      if (pending) return;
      const asked = conversation.current;
      const id = () => nextId.current++;
      const action = "action" in question ? question.action : null;
      const text = "message" in question ? question.message : "";
      setMessages((m) => [...m, { id: id(), role: "user", action, text }]);
      setPending(true);
      try {
        const res = await api.chat(question, category, lang);
        if (asked !== conversation.current) return;
        setMessages((m) => [...m, { id: id(), role: "assistant", action, category, text: res.reply,
                                     products: res.products, compare: res.compare, error: null }]);
      } catch (e) {
        if (asked !== conversation.current) return;
        setMessages((m) => [...m, { id: id(), role: "assistant", action, category, text: null,
                                     products: [], compare: false, error: errorKey(e) }]);
        if (action === null) loadStatus(); // a failed free question may mean Google went offline
      } finally {
        if (asked === conversation.current) setPending(false);
      }
    },
    [category, lang, pending, loadStatus],
  );

  const reset = useCallback(() => {
    conversation.current += 1;
    setMessages([]);
    setPending(false);
    loadStatus();
  }, [loadStatus]);
  return { messages, pending, status, loadStatus, ask, reset };
}
