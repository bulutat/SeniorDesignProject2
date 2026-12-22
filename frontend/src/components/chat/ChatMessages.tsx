import { useI18n } from "../../i18n";
import ChatProductCard from "./ChatProductCard";
import type { ChatMessage } from "./useChat";

interface Props {
  messages: ChatMessage[];
  categoryNames: Record<string, string>; // in the interface language, by category id
  names: Record<string, string>; // criterion names
  compareIds: string[];
  onOpenProduct: (id: string) => void;
  onToggleCompare: (id: string) => void;
  onCompare: (ids: string[]) => void;
}

export default function ChatMessages({ messages, ...rest }: Props) {
  return <>{messages.map((m) => <Message key={m.id} m={m} {...rest} />)}</>;
}

function Message({ m, categoryNames, names, compareIds, onOpenProduct, onToggleCompare, onCompare }:
  Omit<Props, "messages"> & { m: ChatMessage }) {
  const { t } = useI18n();
  if (m.role === "user") return <p className="chat-question">{m.action ? t.chat.actions[m.action] : m.text}</p>;
  const categoryName = (m.category && categoryNames[m.category]) || t.chat.allProducts;
  const text = m.error ? t.chat.errors[m.error]
    : m.action ? (m.products.length ? t.chat.answers[m.action](categoryName) : t.chat.none) : m.text;
  return (
    <>
      <p className={m.error ? "chat-reply failed" : "chat-reply"}>{text}</p>
      {m.products.length > 0 && (
        <ul className="chat-products">
          {m.products.map((p) => (
            <ChatProductCard key={p.id} product={p} names={names} inCompare={compareIds.includes(p.id)}
                             onOpen={onOpenProduct} onToggleCompare={onToggleCompare} />
          ))}
        </ul>
      )}
      {m.compare && m.products.length === 2 && (
        <button type="button" className="btn primary chat-compare" onClick={() => onCompare(m.products.map((p) => p.id))}>
          {t.chat.compareBoth}
        </button>
      )}
    </>
  );
}
