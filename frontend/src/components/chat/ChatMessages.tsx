import { useI18n } from "../../i18n";
import { asListed } from "../../listedProducts";
import { MAX_COMPARE } from "../../personal";
import type { ProductSummary } from "../../types";
import ChatProductCard from "./ChatProductCard";
import SelectionAnswer from "./SelectionAnswer";
import type { ChatMessage } from "./useChat";

interface Props {
  messages: ChatMessage[];
  answerFade: string; // class for the last answer, when it has just come
  categoryNames: Record<string, string>; // in the interface language, by category id
  names: Record<string, string>; // criterion names
  category: string | null; // of the list on the page, and so of the compared products
  compareIds: string[];
  listed: ProductSummary[]; // the products of the page's list
  onOpenProduct: (id: string) => void;
  onToggleCompare: (product: ProductSummary) => void;
  onCompare: (products: ProductSummary[]) => void;
}

export default function ChatMessages({ messages, answerFade, ...rest }: Props) {
  const last = messages[messages.length - 1];
  return <>{messages.map((m) => <Message key={m.id} m={m} fade={m === last ? answerFade : ""} {...rest} />)}</>;
}

function Message({ m, fade, categoryNames, names, category, compareIds, listed, onOpenProduct, onToggleCompare, onCompare }:
  Omit<Props, "messages" | "answerFade"> & { m: ChatMessage; fade: string }) {
  const { t } = useI18n();
  if (m.role === "user") {
    return <p className="chat-question">{m.picked ? t.chat.picked.ask(m.picked) : m.action ? t.chat.actions[m.action] : m.text}</p>;
  }
  const card = (p: ProductSummary) => ({
    product: p, names, inCompare: compareIds.includes(p.id),
    full: p.category === category && compareIds.length >= MAX_COMPARE, onOpen: onOpenProduct, onToggleCompare,
  });
  if (m.selection) {
    return (
      <div className={fade}>
        <SelectionAnswer selection={m.selection} products={m.products} names={names} card={card} onCompare={onCompare} />
      </div>
    );
  }
  const categoryName = (m.category && categoryNames[m.category]) || t.chat.allProducts;
  const products = asListed(m.products, listed);
  const text = m.error ? t.chat.errors[m.error]
    : m.action ? (m.products.length ? t.chat.answers[m.action](categoryName) : t.chat.none) : m.text;
  return (
    <div className={fade}>
      <p className={m.error ? "chat-reply failed" : "chat-reply"}>{text}</p>
      {products.length > 0 && (
        <ul className="chat-products">
          {products.map((p) => <ChatProductCard key={p.id} {...card(p)} />)}
        </ul>
      )}
      {m.compare && m.products.length === 2 && m.products[0].category === m.products[1].category && (
        <button type="button" className="btn primary chat-compare" onClick={() => onCompare(m.products)}>
          {t.chat.compareBoth}
        </button>
      )}
    </div>
  );
}
