import type { ReactElement, ReactNode } from "react";
import { useI18n } from "../../i18n";
import { criterionClass } from "../../scoreParts";
import type { Category } from "../../types";
import { GuideIcon, type GuideIconName } from "./icons";
import { ExampleStrip, WeightBar } from "./visuals";

// Same values as label_shares and min_reviews_for_label in config/categories.yaml; update both together.
const SHARE_PERCENT = 25;
const MIN_REVIEWS = 5;
// Criteria below this weight get the amber tone in the design, so the heavy ones stand out.
const LIGHT_WEIGHT_BELOW = 0.15;

type Body = (props: { category: Category | undefined }) => ReactElement;
type Tone = "green" | "amber" | "strong";

// Texts are in src/i18n (guide.*). Criterion names and weights come from the API.
const STEP_ICONS: GuideIconName[] = ["category", "filter", "pointer", "compare", "sliders", "language"];
const CRITERION_ICONS: Record<string, GuideIconName> = {
  energy_efficiency: "bolt", lifetime_cost: "savings", durability: "shield",
  service: "wrench", price_advantage: "tag", satisfaction: "thumb",
};
// Reviews can be misread and a score is only advice: those two notes get the amber tone.
const LIMIT_ICONS: [GuideIconName, Tone][] = [
  ["clock", "green"], ["bolt", "green"], ["hourglass", "green"],
  ["review", "amber"], ["language", "green"], ["bulb", "amber"],
];

function Tile({ icon, tone = "green" }: { icon: GuideIconName; tone?: Tone }) {
  return <span className={`guide-tile ${tone}`}><GuideIcon name={icon} /></span>;
}

function Intro({ icon, children }: { icon: GuideIconName; children: ReactNode }) {
  return <div className="guide-intro"><Tile icon={icon} tone="strong" /><p>{children}</p></div>;
}

function Heading({ icon, title, badge }: { icon: GuideIconName; title: string; badge?: string }) {
  return (
    <div className="guide-heading">
      <h3><GuideIcon name={icon} />{title}</h3>
      {badge && <span className="guide-count">{badge}</span>}
    </div>
  );
}

function Card({ icon, tone, title, badge, children }:
  { icon: GuideIconName; tone?: Tone; title?: string; badge?: ReactNode; children: ReactNode }) {
  return (
    <div className="guide-card">
      <Tile icon={icon} tone={tone} />
      <div className="guide-card-body">
        {(title || badge) && <div className="guide-card-head">{title && <h4>{title}</h4>}{badge}</div>}
        {children}
      </div>
    </div>
  );
}

function Start() {
  const g = useI18n().t.guide;
  return (
    <>
      <Intro icon="leaf">{g.start.intro}</Intro>
      <Heading icon="help" title={g.start.howTitle} badge={g.stepsCount(g.start.steps.length)} />
      <ol className="guide-stack">
        {g.start.steps.map(([title, body], i) => (
          <li key={title}>
            <Card icon={STEP_ICONS[i] ?? "check"} title={title}
                  badge={<span className="guide-num" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>}>
              <p>{body}</p>
            </Card>
          </li>
        ))}
      </ol>
    </>
  );
}

function Criteria({ category }: { category: Category | undefined }) {
  const g = useI18n().t.guide;
  const criteria = category?.criteria ?? [];
  const total = Math.round(criteria.reduce((sum, c) => sum + c.weight, 0) * 100);
  return (
    <>
      <Intro icon="calculate">{g.criteria.intro} {category && g.criteria.defaults(category.name)}</Intro>
      <Heading icon="checklist" title={g.criteria.title(criteria.length)} badge={g.criteria.total(total)} />
      <WeightBar criteria={criteria} />
      <ul className="guide-stack">
        {criteria.map((c) => {
          const info = g.info[c.id];
          const tone: Tone = c.weight < LIGHT_WEIGHT_BELOW ? "amber" : "green";
          return (
            <li key={c.id}>
              <Card icon={CRITERION_ICONS[c.id] ?? "checklist"} tone={tone} title={c.name}
                    badge={
                      <span className={`guide-weight ${tone}`}>
                        <span className={`key ${criterionClass(c.id)}`} aria-hidden="true" />
                        {g.criteria.weight(Math.round(c.weight * 100))}
                      </span>
                    }>
                {info && (
                  <>
                    <p>{info.measures}</p>
                    <dl className="guide-facts">
                      <div><dt>{g.criteria.source}</dt> <dd>{info.source}</dd></div>
                      <div className="better"><dt>{g.criteria.better}</dt> <dd>{info.better}</dd></div>
                    </dl>
                  </>
                )}
              </Card>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function Reading({ category }: { category: Category | undefined }) {
  const { t } = useI18n();
  const r = t.guide.reading;
  return (
    <div className="guide-stack">
      <Card icon="award" title={r.scoreTitle}>
        <p>{r.scoreText}</p>
        {category && <ExampleStrip criteria={category.criteria} />}
        <ul className="guide-labels">
          <li><span className="guide-pill green">{t.labels.recommended}</span> {r.recommendedRange(SHARE_PERCENT)}</li>
          <li><span className="guide-pill amber">{t.labels.neutral}</span> {r.neutralRange}</li>
          <li><span className="guide-pill red">{t.labels.not_recommended}</span> {r.notRecommendedRange(SHARE_PERCENT)}</li>
          <li><span className="guide-pill grey">{t.labels.low_data}</span> {r.lowDataRange(MIN_REVIEWS)}</li>
        </ul>
      </Card>
      <Card icon="scale" title={r.similarTitle}><p>{r.similarText}</p></Card>
      <Card icon="bars" title={r.whyTitle}>
        <p>
          {r.whyBefore} <span className="pos">{r.up}</span> {r.or} <span className="neg">{r.down}</span>{" "}
          {r.whyAfter}
        </p>
      </Card>
      <Card icon="rule" tone="amber" title={r.noDataTitle}><p>{r.noDataText}</p></Card>
      <Card icon="wallet" title={r.tcoTitle}><p>{r.tcoText}</p></Card>
    </div>
  );
}

function Limits() {
  const l = useI18n().t.guide.limits;
  return (
    <>
      <Intro icon="school">{l.intro}</Intro>
      <ul className="guide-stack">
        {l.items.map((item, i) => {
          const [icon, tone] = LIMIT_ICONS[i] ?? ["info", "green"];
          return <li key={item}><Card icon={icon} tone={tone}><p>{item}</p></Card></li>;
        })}
      </ul>
      <p className="guide-note"><GuideIcon name="info" size={18} />{l.method}</p>
    </>
  );
}

export const GUIDE_TABS = [
  { id: "start", icon: "rocket", Body: Start as Body },
  { id: "criteria", icon: "sliders", Body: Criteria as Body },
  { id: "reading", icon: "insights", Body: Reading as Body },
  { id: "limits", icon: "verified", Body: Limits as Body },
] as const satisfies readonly { id: string; icon: GuideIconName; Body: Body }[];

export type GuideTab = (typeof GUIDE_TABS)[number]["id"];
