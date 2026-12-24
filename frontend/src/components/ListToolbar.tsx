import type { ReactNode } from "react";
import type { ProductSummary } from "../types";
import { useI18n } from "../i18n";
import type { Messages } from "../i18n/tr";
import Dropdown from "./Dropdown";
import {
  DEFAULT_FILTER,
  SORT_KEYS,
  energyClasses,
  isFiltered,
  labelOptions,
  type ListFilter,
  type SortKey,
} from "../listView";

interface Props {
  categoryName: string;
  products: ProductSummary[]; // the full list, before filtering
  shown: number;
  filter: ListFilter;
  onChange: (f: ListFilter) => void;
  children: ReactNode; // the buttons that open the settings
}

const sortText = (t: Messages, k: SortKey) =>
  ({ score: t.list.sortScore, price_asc: t.list.sortPriceAsc, price_desc: t.list.sortPriceDesc,
     energy: t.list.sortEnergy })[k];

// The page title with the number of products, and what narrows or orders them.
export default function ListToolbar({ categoryName, products, shown, filter, onChange, children }: Props) {
  const { t } = useI18n();
  const set = (patch: Partial<ListFilter>) => onChange({ ...filter, ...patch });

  return (
    <div className="list-head">
      <div className="list-title">
        <h1 aria-live="polite">{t.list.heading(shown, products.length, categoryName)}</h1>
        {isFiltered(filter) ? (
          <p>
            <button type="button" className="link" onClick={() => onChange({ ...DEFAULT_FILTER, sort: filter.sort })}>
              {t.list.clear}
            </button>
          </p>
        ) : <p>{t.list.stripHint}</p>}
      </div>
      <div className="list-tools">
        <Dropdown
          label={t.list.energyFilter}
          value={filter.energy}
          options={[{ value: "", text: t.list.allEnergy },
                    ...energyClasses(products).map((c) => ({ value: c, text: t.list.energyOption(c) }))]}
          onChange={(energy) => set({ energy })}
        />
        <Dropdown<ListFilter["label"]>
          label={t.list.labelFilter}
          value={filter.label}
          options={[{ value: "", text: t.list.allLabels },
                    ...labelOptions(products).map((l) => ({ value: l, text: t.labels[l] }))]}
          onChange={(label) => set({ label })}
        />
        <Dropdown<SortKey>
          label={t.list.sort}
          value={filter.sort}
          options={SORT_KEYS.map((k) => ({ value: k, text: sortText(t, k) }))}
          onChange={(sort) => set({ sort })}
        />
        {children}
      </div>
    </div>
  );
}
