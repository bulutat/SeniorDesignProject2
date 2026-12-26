// "Data and limits": where the data comes from, how much of it there is, and what not to expect.
import { useI18n } from "../../i18n";
import { coverage, MIN_REVIEWS } from "../../coverage";
import { inStripOrder } from "../../scoreParts";
import type { Category, ProductSummary } from "../../types";
import { GuideIcon, type GuideIconName } from "./icons";

const SOURCE_ICONS: GuideIconName[] = ["tag", "bolt", "calculate"];
// The groups of the limits, in the order of guide.limits.groups. Reviews can be misread: amber.
const GROUP_ICONS: [GuideIconName, "green" | "amber"][] = [["clock", "green"], ["review", "amber"], ["bulb", "amber"]];

function Meter({ label, value, total }: { label: string; value: number; total: number }) {
  const { formatNum } = useI18n();
  return (
    <li className="meter">
      <span className="meter-label">{label}</span>
      <span className="meter-value">{formatNum(value)} / {formatNum(total)}</span>
      <span className="meter-track" aria-hidden="true"><span style={{ width: `${(value / total) * 100}%` }} /></span>
    </li>
  );
}

function Available({ category, products }: { category: Category; products: ProductSummary[] }) {
  const { t, formatNum } = useI18n();
  const l = t.guide.limits;
  const data = coverage(products.filter((p) => p.category === category.id), category.criteria.map((c) => c.id), MIN_REVIEWS);
  if (!data) return null;
  return (
    <section className="guide-panel">
      <h4>{l.availableTitle}</h4>
      <p>{l.availableText(formatNum(data.total), category.name, formatNum(data.reviews))}</p>
      <h5>{l.fieldsTitle}</h5>
      <ul className="meters">
        {(Object.keys(data.fields) as (keyof typeof data.fields)[]).map((key) => (
          <Meter key={key} label={key === "enoughReviews" ? l.fields.enoughReviews(MIN_REVIEWS) : l.fields[key]}
                 value={data.fields[key]} total={data.total} />
        ))}
      </ul>
      {data.criteria && (
        <>
          <h5>{l.criteriaTitle}</h5>
          <ul className="meters">
            {inStripOrder(category.criteria, (c) => c.id).map((c) => (
              <Meter key={c.id} label={c.name} value={data.criteria![c.id]} total={data.total} />
            ))}
          </ul>
          <p className="label-note">{l.medianNote}</p>
        </>
      )}
    </section>
  );
}

export default function Limits({ category, products }: { category: Category | undefined; products: ProductSummary[] }) {
  const l = useI18n().t.guide.limits;
  return (
    <div className="guide-stack">
      <p className="guide-lead">{l.intro}</p>
      <section className="guide-panel">
        <h4>{l.sourcesTitle}</h4>
        <ul className="guide-rows">
          {l.sources.map((source, i) => (
            <li key={source.title}>
              <GuideIcon name={SOURCE_ICONS[i] ?? "info"} />
              <div><strong>{source.title}</strong><p>{source.text}</p></div>
            </li>
          ))}
        </ul>
      </section>
      {category && <Available category={category} products={products} />}
      {l.groups.map((group, i) => {
        const [icon, tone] = GROUP_ICONS[i] ?? ["info", "green"];
        return (
          <section key={group.title} className={`guide-panel limits ${tone}`}>
            <h4><GuideIcon name={icon} size={18} />{group.title}</h4>
            <ul>{group.items.map((item) => <li key={item}>{item}</li>)}</ul>
          </section>
        );
      })}
      <p className="guide-note"><GuideIcon name="info" size={18} />{l.method}</p>
    </div>
  );
}
