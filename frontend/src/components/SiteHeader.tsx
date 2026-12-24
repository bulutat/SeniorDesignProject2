import { useI18n } from "../i18n";
import type { Category } from "../types";
import LanguageSelect from "./LanguageSelect";

interface Props {
  categories: Category[];
  category: string | null;
  query: string;
  onCategory: (id: string) => void;
  onQuery: (query: string) => void;
  onHelp: () => void;
}

export default function SiteHeader({ categories, category, query, onCategory, onQuery, onHelp }: Props) {
  const { t } = useI18n();
  return (
    <header className="site-head">
      <button type="button" className="brand" title={t.app.reload} onClick={() => window.location.reload()}>
        GreenChoice
      </button>
      <nav className="tabs" aria-label={t.app.categoriesNav}>
        {categories.map((c) => (
          <button key={c.id} type="button" className={c.id === category ? "tab active" : "tab"}
                  aria-current={c.id === category ? "true" : undefined} onClick={() => onCategory(c.id)}>
            {c.name}
          </button>
        ))}
      </nav>
      <label className="search">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor"
             strokeWidth="1.8" strokeLinecap="round"><circle cx="8" cy="8" r="5.2" /><path d="M12 12l4 4" /></svg>
        <input type="search" placeholder={t.list.search} aria-label={t.list.search}
               value={query} onChange={(e) => onQuery(e.target.value)} />
      </label>
      <div className="head-actions">
        <LanguageSelect />
        <button type="button" className="help-button" onClick={onHelp}>{t.app.help}</button>
      </div>
    </header>
  );
}
