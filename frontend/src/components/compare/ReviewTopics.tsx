import { MIN_MENTIONS, mentionedTopics } from "../../compareDetails";
import { useI18n } from "../../i18n";
import type { ProductDetail } from "../../types";
import CompareGrid from "./CompareGrid";
import Panel from "./Panel";
import TopicOpinion from "./TopicOpinion";

// How often the reviews speak well or badly of a topic.
export default function ReviewTopics({ items }: { items: ProductDetail[] }) {
  const { t } = useI18n();
  const topics = mentionedTopics(items);
  return (
    <Panel title={t.compare.reviewsTitle} intro={topics.length > 0 ? t.compare.reviewsIntro(MIN_MENTIONS) : undefined}
           action={topics.length > 0 && (
             <ul className="topic-keys">
               <li><i className="topic-pos" aria-hidden="true" />{t.compare.positiveKey}</li>
               <li><i className="topic-neg" aria-hidden="true" />{t.compare.negativeKey}</li>
             </ul>
           )}>
      {topics.length === 0 ? <p className="muted">{t.compare.noTopics}</p> : (
        <CompareGrid corner={t.compare.topic} items={items} note={(p) => t.list.reviews(p.review_stats.n_reviews)}>
          {topics.map((topic) => (
            <tr key={topic}>
              <th scope="row">{t.compare.topics[topic] ?? topic}</th>
              {items.map((p) => {
                const { pos, neg } = p.review_stats.aspects[topic] ?? { pos: 0, neg: 0 };
                return <td key={p.id}><TopicOpinion pos={pos} neg={neg} /></td>;
              })}
            </tr>
          ))}
        </CompareGrid>
      )}
    </Panel>
  );
}
