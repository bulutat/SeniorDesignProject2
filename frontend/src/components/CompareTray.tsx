import { useI18n } from "../i18n";
import { MAX_COMPARE } from "../personal";

interface Props {
  count: number;
  names: string[]; // of the selected products that are in the current list
  onCompare: () => void;
  onClear: () => void;
}

// Products picked for comparison, kept in sight at the bottom of the window.
export default function CompareTray({ count, names, onCompare, onClear }: Props) {
  const { t } = useI18n();
  return (
    <div className="tray no-print" role="region" aria-label={t.compare.title}>
      <div className="tray-text" aria-live="polite">
        <strong>{t.list.selected(count)}</strong>
        <span>
          {count >= MAX_COMPARE && `${t.list.full(MAX_COMPARE)} `}
          {count < 2 ? t.list.selectOneMore : names.join(", ")}
        </span>
      </div>
      <div className="tray-actions">
        <button type="button" className="btn" onClick={onClear}>{t.list.clearSelection}</button>
        <button type="button" className="btn primary" disabled={count < 2} onClick={onCompare}>{t.list.compare}</button>
      </div>
    </div>
  );
}
