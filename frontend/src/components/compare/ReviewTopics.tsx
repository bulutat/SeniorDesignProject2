import { MIN_MENTIONS, mentionedTopics } from "../../compareDetails";
import { useI18n } from "../../i18n";
import type { ProductDetail } from "../../types";
import CompareGrid from "./CompareGrid";
import Panel from "./Panel";

// How often the reviews speak well or badly of a topic.
export default function ReviewTopics({ items }: { items: ProductDetail[] }) {
  const { t } = useI18n();
  const topics = mentionedTopics(items);
  return (
    <Panel title={t.compare.reviewsTitle} intro={topics.length > 0 ? t.compare.reviewsIntro(MIN_MENTIONS) : undefined}>
      {topics.length === 0 ? <p className="muted">{t.compare.noTopics}</p> : (
        <CompareGrid corner={t.compare.topic} items={items} note={(p) => t.list.reviews(p.review_stats.n_reviews)}>
          {topics.map((topic) => (
            <tr key={topic}>
              <th scope="row">{t.compare.topics[topic] ?? topic}</th>
              {items.map((p) => {
                const { pos, neg } = p.review_stats.aspects[topic] ?? { pos: 0, neg: 0 };
                const n = pos + neg;
                if (n === 0) return <td key={p.id} className="muted">{t.compare.notMentioned}</td>;
                const text = [pos > 0 && t.compare.positive(pos), neg > 0 && t.compare.negative(neg)].filter(Boolean).join(", ");
                if (n < MIN_MENTIONS) return <td key={p.id} className="muted">{text} <span className="chip">{t.compare.few}</span></td>;
                return (
                  <td key={p.id}>
                    <span className="topic-bar" aria-hidden="true">
                      {pos > 0 && <span className="topic-pos" style={{ flexGrow: pos }} />}
                      {neg > 0 && <span className="topic-neg" style={{ flexGrow: neg }} />}
                    </span>
                    {text}
                  </td>
                );
              })}
            </tr>
          ))}
        </CompareGrid>
      )}
    </Panel>
  );
}
