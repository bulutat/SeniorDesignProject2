import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, api } from "./api";
import { useI18n } from "./i18n";
import LanguageSelect from "./components/LanguageSelect";
import type { Category, ProductSummary } from "./types";
import ProductList from "./components/ProductList";
import ProductDetailPanel from "./components/ProductDetailPanel";
import WeightPanel from "./components/WeightPanel";
import CostPanel from "./components/CostPanel";
import CompareTable from "./components/CompareTable";
import ListToolbar from "./components/ListToolbar";
import GuideDrawer from "./components/GuideDrawer";
import ChatWidget from "./components/chat/ChatWidget";
import type { GuideTab } from "./components/guide/sections";
import { DEFAULT_FILTER, applyFilter, type ListFilter } from "./listView";
import { readShared, shareUrl, type Costs, type Weights } from "./personal";

type JumpTarget = "product-detail" | "compare-table";
const JUMP_POLL_MS = 100;
const JUMP_TRIES = 20; // the target may wait for its data; give up after about 2 s

export default function App() {
  const { lang, t } = useI18n();
  const [categories, setCategories] = useState<Category[]>([]);
  const [shared] = useState(() => readShared(window.location.search)); // a shared comparison, if any
  const [category, setCategory] = useState<string | null>(null);
  const [weights, setWeights] = useState<Weights | null>(shared.weights);
  const [costs, setCosts] = useState<Costs>(shared.costs);
  const personal = useMemo(() => ({ weights, costs }), [weights, costs]);
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>(shared.compareIds);
  const [error, setError] = useState<unknown>(null);
  const [filter, setFilter] = useState<ListFilter>(DEFAULT_FILTER);
  const [guideTab, setGuideTab] = useState<GuideTab | null>(null); // null = guide closed
  const closeGuide = useCallback(() => setGuideTab(null), []);

  // Reloaded on a language change for the translated category and criterion names.
  // The selected category, filters, comparison and custom weights stay as they are.
  useEffect(() => {
    api.categories(lang)
      .then((cats) => {
        setCategories(cats);
        setCategory((cur) => cur ?? cats.find((c) => c.id === shared.category)?.id ?? cats[0]?.id ?? null);
      })
      .catch(setError);
  }, [lang]);

  // Not reloaded on a language change: the list shows labels from their id.
  useEffect(() => {
    if (!category) return;
    let current = true;
    (weights ? api.customScore(category, weights, lang) : api.products(category, lang))
      .then((p) => current && setProducts(p))
      .catch((e) => current && setError(e));
    return () => {
      current = false;
    };
  }, [category, weights]);

  const openCategory = (id: string) => {
    if (id === category) return;
    setCategory(id);
    setWeights(null); // the default weights differ between categories
    setSelected(null);
    setCompareIds([]);
    setFilter(DEFAULT_FILTER);
  };

  // The API's own message is Turkish, so it is shown only in Turkish.
  const errorText =
    error instanceof ApiError
      ? lang === "tr" && error.detail ? error.detail : t.app.requestFailed(error.status)
      : error instanceof Error ? error.message : null;

  const current = categories.find((c) => c.id === category);
  const visible = useMemo(() => applyFilter(products, filter), [products, filter]);

  const toggleCompare = (id: string) =>
    setCompareIds((ids) =>
      ids.includes(id) ? ids.filter((x) => x !== id) : ids.length < 4 ? [...ids, id] : ids,
    );

  // From the chat: show the product or the comparison, then scroll there once it is on the page.
  const [jumpTo, setJumpTo] = useState<JumpTarget | null>(null);
  useEffect(() => {
    if (!jumpTo) return;
    let tries = 0;
    const timer = window.setInterval(() => {
      const target = document.getElementById(jumpTo);
      if (!target && ++tries < JUMP_TRIES) return;
      window.clearInterval(timer);
      setJumpTo(null);
      const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "start" });
    }, JUMP_POLL_MS);
    return () => window.clearInterval(timer);
  }, [jumpTo]);
  const openFromChat = useCallback((id: string) => { setSelected(id); setJumpTo("product-detail"); }, []);
  const compareFromChat = useCallback((ids: string[]) => { setCompareIds(ids); setJumpTo("compare-table"); }, []);
  const categoryNames = useMemo(() => Object.fromEntries(categories.map((c) => [c.id, c.name])), [categories]);

  return (
    <div className="app">
      <header className="top">
        <div className="top-row">
          <h1>GreenChoice</h1>
          <div className="top-actions">
            <LanguageSelect />
            <button className="help-button" onClick={() => setGuideTab("start")}>
              <span className="help-icon" aria-hidden="true">?</span> {t.app.help}
            </button>
          </div>
        </div>
        <p>{t.app.subtitle}</p>
        <nav className="tabs" aria-label={t.app.categoriesNav}>
          {categories.map((c) => (
            <button
              key={c.id}
              className={c.id === category ? "tab active" : "tab"}
              onClick={() => openCategory(c.id)}
            >
              {c.name} <span className="muted">({c.product_count})</span>
            </button>
          ))}
        </nav>
      </header>

      {errorText && <div className="error">{errorText}</div>}

      {current && (
        <WeightPanel
          category={current}
          weights={weights}
          onApply={setWeights}
        />
      )}
      {current && <CostPanel category={current.id} costs={costs} onApply={setCosts} />}

      {compareIds.length >= 2 && (
        <CompareTable
          ids={compareIds}
          criteria={current?.criteria ?? []}
          personal={personal}
          link={shareUrl(window.location.href, { category, compareIds, weights, costs })}
        />
      )}

      <main className="layout">
        <section className="list-column">
          <ListToolbar
            products={products}
            shown={visible.length}
            filter={filter}
            onChange={setFilter}
          />
          {products.length > 0 && visible.length === 0 ? (
            <p className="panel empty">{t.app.noMatch}</p>
          ) : (
            <ProductList
              products={visible}
              selected={selected}
              compareIds={compareIds}
              onSelect={setSelected}
              onToggleCompare={toggleCompare}
            />
          )}
        </section>
        {selected ? (
          <ProductDetailPanel id={selected} criteria={current?.criteria ?? []} personal={personal} />
        ) : (
          <aside className="panel empty">
            <p>{t.app.pickProduct}</p>
            <button className="link" onClick={() => setGuideTab("reading")}>
              {t.app.howToRead}
            </button>
          </aside>
        )}
      </main>

      <ChatWidget
        category={category}
        categoryNames={categoryNames}
        compareIds={compareIds}
        onOpenProduct={openFromChat}
        onToggleCompare={toggleCompare}
        onCompare={compareFromChat}
      />

      <GuideDrawer
        open={guideTab !== null}
        tab={guideTab ?? "start"}
        category={current}
        onTab={setGuideTab}
        onClose={closeGuide}
      />
    </div>
  );
}
