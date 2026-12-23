import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, api } from "./api";
import { useI18n } from "./i18n";
import type { Category, ProductSummary } from "./types";
import ProductList from "./components/ProductList";
import ProductDetailPanel from "./components/ProductDetailPanel";
import WeightPanel from "./components/WeightPanel";
import CostPanel from "./components/CostPanel";
import CompareTable from "./components/CompareTable";
import CompareTray from "./components/CompareTray";
import SiteHeader from "./components/SiteHeader";
import StripLegend from "./components/StripLegend";
import ListToolbar from "./components/ListToolbar";
import GuideDrawer from "./components/GuideDrawer";
import ChatWidget from "./components/chat/ChatWidget";
import type { GuideTab } from "./components/guide/sections";
import { DEFAULT_FILTER, applyFilter, type ListFilter } from "./listView";
import { MAX_COMPARE, NO_COSTS, readShared, shareUrl, type Costs, type Weights } from "./personal";
import { criterionNames } from "./scoreParts";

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
  const [comparing, setComparing] = useState(shared.compareIds.length >= 2); // the table is open
  const [detailed, setDetailed] = useState(shared.detailed); // with charts instead of the summary table
  // A compared product was not found: "drop" until the list is here to tell which, then "told".
  const [missing, setMissing] = useState<"drop" | "told" | null>(null);
  const onMissing = useCallback(() => setMissing("drop"), []);
  const [settings, setSettings] = useState<"weights" | "costs" | null>(null);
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
    (weights ? api.customScore(category, personal, lang) : api.products(category, costs, lang))
      .then((p) => {
        if (!current) return;
        setProducts(p);
        setError(null);
      })
      .catch((e) => {
        if (!current) return;
        setProducts([]); // never the previous category's products under this one's title
        setError(e);
      });
    return () => {
      current = false;
    };
  }, [category, personal]);

  const clearCompare = () => { setCompareIds([]); setComparing(false); setMissing(null); };
  // Taking the open product out of the comparison also closes its details; otherwise it looks still selected.
  const clearSelection = () => {
    if (selected && compareIds.includes(selected)) setSelected(null);
    clearCompare();
  };
  const openCategory = (id: string) => {
    if (id === category) return;
    setCategory(id);
    setWeights(null); // the default weights differ between categories
    setSelected(null);
    clearCompare();
    setFilter(DEFAULT_FILTER);
  };

  // The API's own message is Turkish, so it is shown only in Turkish.
  const errorText =
    error instanceof ApiError
      ? lang === "tr" && error.detail ? error.detail : t.app.requestFailed(error.status)
      : error instanceof Error ? error.message : null;

  const current = categories.find((c) => c.id === category);
  const visible = useMemo(() => applyFilter(products, filter), [products, filter]);

  useEffect(() => {
    if (missing !== "drop" || !products.length) return;
    const listed = new Set(products.map((p) => p.id));
    setCompareIds((ids) => ids.filter((id) => listed.has(id)));
    setMissing("told");
  }, [missing, products]);

  const toggleCompare = (id: string) => {
    setMissing(null);
    if (id === selected && compareIds.includes(id)) setSelected(null);
    setCompareIds((ids) =>
      ids.includes(id) ? ids.filter((x) => x !== id) : ids.length < MAX_COMPARE ? [...ids, id] : ids,
    );
  };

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
  const openCompare = useCallback(() => { setComparing(true); setJumpTo("compare-table"); }, []);
  // An older answer can be about the other category. Scores of two categories cannot be compared, so
  // the page moves to that category and the comparison starts again there.
  const compareFromChat = (found: ProductSummary[]) => {
    openCategory(found[0].category);
    setCompareIds(found.map((p) => p.id));
    openCompare();
  };
  const toggleFromChat = (p: ProductSummary) => {
    if (p.category === category) return toggleCompare(p.id);
    openCategory(p.category);
    setCompareIds([p.id]);
  };
  const names = useMemo(() => criterionNames(current?.criteria ?? []), [current]);
  const ownCosts = Object.keys(NO_COSTS).some((k) => costs[k as keyof Costs] != null);
  const settingsButton = (id: "weights" | "costs", inUse: boolean) => (
    <button type="button" className={inUse ? "btn on" : "btn"} aria-expanded={settings === id} aria-controls="settings"
            onClick={() => setSettings(settings === id ? null : id)}>
      {t[id].open}
    </button>
  );
  const categoryNames = useMemo(() => Object.fromEntries(categories.map((c) => [c.id, c.name])), [categories]);

  return (
    <div className={compareIds.length ? "app has-tray" : "app"}>
      <SiteHeader
        categories={categories}
        category={category}
        query={filter.query}
        onCategory={openCategory}
        onQuery={(query) => setFilter({ ...filter, query })}
        onHelp={() => setGuideTab("start")}
      />

      <div className="content">
        {errorText && <div className="error">{errorText}</div>}

        {current && (
          <ListToolbar
            categoryName={current.name}
            products={products}
            shown={visible.length}
            filter={filter}
            onChange={setFilter}
          >
            {settingsButton("costs", ownCosts)}
            {settingsButton("weights", weights !== null)}
          </ListToolbar>
        )}
        {current && settings === "weights" && <WeightPanel category={current} weights={weights} onApply={setWeights} />}
        {current && settings === "costs" && <CostPanel category={current.id} costs={costs} onApply={setCosts} />}

        {missing === "told" && <p className="error" role="status">{t.compare.missing}</p>}
        {comparing && compareIds.length >= 2 && missing !== "drop" && (
          <CompareTable
            ids={compareIds}
            criteria={current?.criteria ?? []}
            personal={personal}
            products={products}
            detailed={detailed}
            onDetailed={setDetailed}
            link={shareUrl(window.location.href, { category, compareIds, detailed, weights, costs })}
            onClose={() => setComparing(false)}
            onMissing={onMissing}
          />
        )}

        <main className="layout">
          <section>
            <StripLegend criteria={current?.criteria ?? []} />
            {products.length > 0 && visible.length === 0 ? (
              <p className="empty-list">{t.app.noMatch}</p>
            ) : (
              <ProductList
                products={visible}
                names={names}
                years={current?.lifetime_years ?? 0}
                selected={selected}
                compareIds={compareIds}
                onSelect={setSelected}
                onToggleCompare={toggleCompare}
              />
            )}
          </section>
          {selected ? (
            <ProductDetailPanel id={selected} names={names} personal={personal} onClose={() => setSelected(null)} />
          ) : (
            <aside className="detail empty">
              <p>{t.app.pickProduct}</p>
              <button type="button" className="link" onClick={() => setGuideTab("reading")}>
                {t.app.howToRead}
              </button>
            </aside>
          )}
        </main>
      </div>

      {compareIds.length > 0 && (
        <CompareTray
          count={compareIds.length}
          names={compareIds.flatMap((id) => products.find((p) => p.id === id)?.name ?? [])}
          onCompare={openCompare}
          onClear={clearSelection}
        />
      )}

      <ChatWidget
        category={category}
        categoryNames={categoryNames}
        names={names}
        compareIds={compareIds}
        onOpenProduct={openFromChat}
        onToggleCompare={toggleFromChat}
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
