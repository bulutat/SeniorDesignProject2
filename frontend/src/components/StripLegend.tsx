import { useI18n } from "../i18n";
import { criterionClass, inStripOrder } from "../scoreParts";
import type { Criterion } from "../types";

// What each colour of the score strips stands for.
export default function StripLegend({ criteria }: { criteria: Criterion[] }) {
  const { t } = useI18n();
  return (
    <ul className="legend">
      {inStripOrder(criteria, (c) => c.id).map((c) => (
        <li key={c.id}><span className={`key ${criterionClass(c.id)}`} aria-hidden="true" />{c.name}</li>
      ))}
      <li><span className="key c-nodata" aria-hidden="true" />{t.list.noDataKey}</li>
    </ul>
  );
}
