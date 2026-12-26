// The small moving pictures of the guide: they fill once when their section is opened.
import { useI18n } from "../../i18n";
import { criterionClass, criterionNames, inStripOrder } from "../../scoreParts";
import type { Criterion } from "../../types";
import ScoreStrip from "../ScoreStrip";

// The sub-scores of the made-up product in the example. "service" stands for a criterion without data.
const EXAMPLE_SCORES: Record<string, number> = {
  energy_efficiency: 85, lifetime_cost: 75, price_advantage: 60, durability: 80, service: 50, satisfaction: 90,
};
const EXAMPLE_NO_DATA = "service";

// The weights as one bar in the colours of the score strips: what 100 points are made of.
export function WeightBar({ criteria }: { criteria: Criterion[] }) {
  const g = useI18n().t.guide;
  const ordered = inStripOrder(criteria, (c) => c.id);
  const text = ordered.map((c) => `${c.name}: ${g.criteria.weight(Math.round(c.weight * 100))}`).join(", ");
  return (
    <span className="strip tall guide-fill guide-weights" role="img" aria-label={text} title={text}>
      {ordered.map((c) => <span key={c.id} className={criterionClass(c.id)} style={{ width: `${c.weight * 100}%` }} />)}
    </span>
  );
}

// How a score strip is read, shown with the category's own weights.
export function ExampleStrip({ criteria }: { criteria: Criterion[] }) {
  const r = useI18n().t.guide.reading;
  const points = Object.fromEntries(criteria.map((c) => [c.id, c.weight * (EXAMPLE_SCORES[c.id] ?? 50)]));
  const score = Math.round(Object.values(points).reduce((sum, p) => sum + p, 0));
  return (
    <figure className="guide-example">
      <div className="guide-fill">
        <ScoreStrip product={{ score, points, imputed: [EXAMPLE_NO_DATA] }} names={criterionNames(criteria)} />
      </div>
      <figcaption>{r.example(score)}</figcaption>
    </figure>
  );
}
