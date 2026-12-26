import type { ReactElement, ReactNode } from "react";
import { useI18n } from "../../i18n";
import { criterionClass } from "../../scoreParts";
import type { Category, ProductSummary } from "../../types";
import StripLegend from "../StripLegend";
import { GuideIcon, type GuideIconName } from "./icons";
import LabelChart from "./LabelChart";
import Limits from "./Limits";
import { ExampleStrip, WeightBar } from "./visuals";

// Criteria below this weight get the amber tone in the design, so the heavy ones stand out.
const LIGHT_WEIGHT_BELOW = 0.15;

export interface GuideData {
  category: Category | undefined;
  products: ProductSummary[]; // of the open category, for the pictures
}
type Body = (props: GuideData) => ReactElement;
type Tone = "green" | "amber" | "strong";

// Texts are in src/i18n (guide.*). Criterion names and weights come from the API.
const STEP_ICONS: GuideIconName[] = ["category", "filter", "pointer", "compare", "sliders", "language"];
const CRITERION_ICONS: Record<string, GuideIconName> = {
  energy_efficiency: "bolt", lifetime_cost: "savings", durability: "shield",
  service: "wrench", price_advantage: "tag", satisfaction: "thumb",
};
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

function Criteria({ category }: GuideData) {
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

function Reading({ category, products }: GuideData) {
  const { t } = useI18n();
  const r = t.guide.reading;
  return (
    <div className="guide-stack">
      <Card icon="award" title={r.scoreTitle}>
        <p>{r.scoreText}</p>
        {category && <ExampleStrip criteria={category.criteria} />}
        {category && <StripLegend criteria={category.criteria} />}
      </Card>
      <Card icon="scale" title={r.labelsTitle}>
        {category && <LabelChart category={category} products={products} />}
      </Card>
      <Card icon="compare" title={r.similarTitle}><p>{r.similarText}</p></Card>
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

export const GUIDE_TABS = [
  { id: "start", icon: "rocket", Body: Start as Body },
  { id: "criteria", icon: "sliders", Body: Criteria as Body },
  { id: "reading", icon: "insights", Body: Reading as Body },
  { id: "limits", icon: "verified", Body: Limits as Body },
] as const satisfies readonly { id: string; icon: GuideIconName; Body: Body }[];

export type GuideTab = (typeof GUIDE_TABS)[number]["id"];
