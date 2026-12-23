import { MIN_MENTIONS, positivePercent } from "../../compareDetails";
import { useI18n } from "../../i18n";

interface Props {
  pos: number;
  neg: number;
}

// What the reviews of one product say about a topic: the share that is positive as a bar, or one dot
// per review when too few reviews mention it for a share to mean anything.
export default function TopicOpinion({ pos, neg }: Props) {
  const { t } = useI18n();
  const n = pos + neg;
  if (n === 0) return <span className="muted">{t.compare.notMentioned}</span>;
  const counts = t.compare.reviewCounts(pos, neg);
  if (n < MIN_MENTIONS) {
    return (
      <span className="topic-few">
        <span className="topic-dots" aria-hidden="true">
          {Array.from({ length: n }, (_, i) => <i key={i} className={i < pos ? "topic-pos" : "topic-neg"} />)}
        </span>
        <span>{counts}</span>
        <span className="chip">{t.compare.few}</span>
      </span>
    );
  }
  const percent = positivePercent(pos, neg);
  return (
    <span className="topic-share">
      <span className="topic-bar" aria-hidden="true">
        {pos > 0 && <span className="topic-pos" style={{ flexGrow: pos }} />}
        {neg > 0 && <span className="topic-neg" style={{ flexGrow: neg }} />}
      </span>
      <strong>{pos > 0 ? t.compare.sharePositive(percent) : t.compare.shareNegative(100)}</strong>
      <span className="muted">{pos > 0 && neg > 0 ? counts : t.compare.mentions(n)}</span>
    </span>
  );
}
