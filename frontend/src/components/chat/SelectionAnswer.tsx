// The assistant's answer about the products chosen on the page. Every number is from our own data.
import type { ComponentProps } from "react";
import { useI18n } from "../../i18n";
import type { ProductSummary } from "../../types";
import ChatProductCard from "./ChatProductCard";
import type { Selection } from "./useChat";

interface Props {
  selection: Selection;
  products: ProductSummary[];
  names: Record<string, string>; // criterion names
  card: (product: ProductSummary) => ComponentProps<typeof ChatProductCard>;
  onCompare: (products: ProductSummary[]) => void;
}

export default function SelectionAnswer({ selection, products, names, card, onCompare }: Props) {
  const { t, formatTl } = useI18n();
  const texts = t.chat.picked;
  const { summary, years } = selection;
  const byId = new Map(products.map((p) => [p.id, p]));
  const ordered = summary.order.flatMap((id) => byId.get(id) ?? []);
  const name = (id: string) => byId.get(id)?.name ?? "";
  const score = (id: string) => Math.round(byId.get(id)?.score ?? 0);

  const lines: string[] = [];
  const { lead, cheapest, lowestTotal } = summary;
  if (lead?.tie) lines.push(texts.tie(lead.score));
  else if (lead) {
    lines.push(texts.leads(name(lead.first), score(lead.first), score(lead.second)));
    if (lead.reason) lines.push(texts.because(names[lead.reason] ?? lead.reason));
  }
  // One sentence when the same product is the cheapest both ways, and no third time its long name.
  if (cheapest && cheapest === lowestTotal?.id) {
    lines.push(lead && !lead.tie && lead.first === cheapest ? texts.bothLeader(years) : texts.both(name(cheapest), years));
  } else {
    if (cheapest) lines.push(texts.cheapest(name(cheapest)));
    if (lowestTotal) lines.push(texts.lowestTotal(name(lowestTotal.id), years));
  }
  if (lowestTotal?.unknown) lines.push(texts.unknownTotals(lowestTotal.unknown));

  return (
    <>
      {ordered.length > 1 ? (
        <>
          <ul className="chat-reply chat-verdicts">{lines.map((line) => <li key={line}>{line}</li>)}</ul>
          <button type="button" className="btn primary chat-compare" onClick={() => onCompare(ordered)}>{texts.table}</button>
        </>
      ) : <p className="chat-reply">{texts.one}</p>}
      <ul className="chat-products">
        {ordered.map((p) => {
          const { best, worst } = summary.traits[p.id];
          return (
            <ChatProductCard key={p.id} {...card(p)}>
              <p className="chat-total">{p.total_cost_tl === null ? texts.totalUnknown : texts.total(formatTl(p.total_cost_tl), years)}</p>
              <dl className="chat-traits">
                {best && <div><dt>{texts.best}</dt><dd>{names[best] ?? best}</dd></div>}
                {worst && <div><dt>{texts.worst}</dt><dd>{names[worst] ?? worst}</dd></div>}
              </dl>
            </ChatProductCard>
          );
        })}
      </ul>
      {ordered.length === 1 && <p className="chat-reply chat-hint">{texts.addOne}</p>}
    </>
  );
}
