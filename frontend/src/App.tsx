import { useCallback, useEffect, useMemo, useRef, useState, type ComponentProps } from "react";
import { ApiError, api } from "./api";
import { useI18n } from "./i18n";
import type { Category, CostOptions, ProductSummary } from "./types";
import ProductList from "./components/ProductList";
import ProductDetailPanel from "./components/ProductDetailPanel";
import Unfold from "./components/Unfold";
import WeightPanel from "./components/WeightPanel";
import { FADE_OUT_MS } from "./motion";
import CostPanel from "./components/CostPanel";
import CompareTable from "./components/CompareTable";
import CompareTray from "./components/CompareTray";
import SiteHeader from "./components/SiteHeader";
import StripLegend from "./components/StripLegend";
import ListToolbar from "./components/ListToolbar";
import Intro from "./components/Intro";
import GuideDrawer from "./components/GuideDrawer";
import CategorySwitch from "./components/transition/CategorySwitch";
import ChatWidget from "./components/chat/ChatWidget";
import type { GuideTab } from "./components/guide/sections";
import { DEFAULT_FILTER, applyFilter, type ListFilter } from "./listView";
import { MAX_COMPARE, NO_COSTS, readShared, shareUrl, type Costs, type Weights } from "./personal";
import { criterionNames } from "./scoreParts";
import { switchScene, type SceneKind } from "./switchScene";
import { hasWebGL } from "./scene3d/webgl";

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

  // The side panel shows the introduction (null) or a product. On a change the old content fades out
  // first, then the new one fades in. There is nothing to wait for where the old content is hidden
  // (the introduction on small screens) or motion is not wanted.
  const side = useRef<HTMLElement>(null);
  const [shown, setShown] = useState<string | null>(null);
  const leaving = shown !== selected;
  useEffect(() => {
    if (shown === selected) return;
    const fades = side.current && getComputedStyle(side.current).display !== "none"
      && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!fades) return setShown(selected);
    const timer = window.setTimeout(() => setShown(selected), FADE_OUT_MS);
    return () => window.clearTimeout(timer);
  }, [selected, shown]);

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
  // The page of the old category fades out, then everything changes at once and the new one fades in.
  // `then` runs after the change; the chat uses it to choose products of the new category.
  const [nextCategory, setNextCategory] = useState<string | null>(null);
  const categoryTimer = useRef<number>();
  // The scene played over the page while it changes (components/transition).
  const [switching, setSwitching] = useState<{ id: string; kind: SceneKind } | null>(null);
  const endSwitch = useCallback(() => setSwitching(null), []);
  const openCategory = (id: string, then?: () => void) => {
    window.clearTimeout(categoryTimer.current);
    if (id === category) {
      setNextCategory(null); // back to the open category before it was gone
      setSwitching(null);
      return then?.();
    }
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    // Not for a jump from the chat: that scrolls to what was asked for and puts the focus there.
    const kind = then ? null : switchScene(category, id, { reducedMotion, webgl: !reducedMotion && hasWebGL() });
    setSwitching(kind && { id, kind });
    setNextCategory(id);
    const change = () => {
      setNextCategory(null);
      setCategory(id);
      setWeights(null); // the default weights differ between categories
      setSelected(null);
      setShown(null);
      clearCompare();
      setTableKept(false);
      setFilter(DEFAULT_FILTER);
      then?.();
    };
    if (reducedMotion) change();
    else categoryTimer.current = window.setTimeout(change, FADE_OUT_MS);
  };
  // Hidden until the products of the new category are here.
  const changing = nextCategory !== null || (products.length > 0 && products[0].category !== category);

  // The API's own message is Turkish, so it is shown only in Turkish.
  const errorText =
    error instanceof ApiError
      ? lang === "tr" && error.detail ? error.detail : t.app.requestFailed(error.status)
      : error instanceof Error ? error.message : null;

  const current = categories.find((c) => c.id === category);
  const visible = useMemo(() => applyFilter(products, filter), [products, filter]);

  // Compared products must be in the open category's list: a removed product, or in a hand-made
  // address one of the other category, whose score cannot be compared, is dropped with a message.
  useEffect(() => {
    if (!products.length || products[0].category !== category) return;
    const listed = new Set(products.map((p) => p.id));
    if (missing !== "drop" && compareIds.every((id) => listed.has(id))) return;
    setCompareIds((ids) => ids.filter((id) => listed.has(id)));
    setMissing("told");
  }, [missing, products, compareIds, category]);

  const toggleCompare = useCallback((id: string) => {
    setMissing(null);
    if (id === selected && compareIds.includes(id)) setSelected(null);
    setCompareIds((ids) =>
      ids.includes(id) ? ids.filter((x) => x !== id) : ids.length < MAX_COMPARE ? [...ids, id] : ids,
    );
  }, [selected, compareIds]);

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
  const openProduct = useCallback((id: string) => { setSelected(id); setJumpTo("product-detail"); }, []);
  const openCompare = useCallback(() => { setComparing(true); setJumpTo("compare-table"); }, []);
  // An older answer can be about the other category. Scores of two categories cannot be compared, so
  // the page moves to that category and the comparison starts again there.
  const compareFromChat = (found: ProductSummary[]) => {
    openCategory(found[0].category, () => {
      setCompareIds(found.map((p) => p.id));
      openCompare();
    });
  };
  const toggleFromChat = (p: ProductSummary) => {
    if (p.category === category) return toggleCompare(p.id);
    openCategory(p.category, () => setCompareIds([p.id]));
  };
  const names = useMemo(() => criterionNames(current?.criteria ?? []), [current]);
  const ownCosts = Object.keys(NO_COSTS).some((k) => costs[k as keyof Costs] != null);
  // The panel on the page. It closes before the other one opens, so it can differ from `settings`.
  const [panel, setPanel] = useState(settings);
  // The standard tariff is loaded with the page: the panel needs its full height when it starts to open.
  // If that failed, it is tried again when the panel is asked for.
  const [costOptions, setCostOptions] = useState<CostOptions | null>(null);
  const costsAsked = settings === "costs";
  useEffect(() => {
    if (!costOptions) api.costOptions().then(setCostOptions).catch(() => undefined);
  }, [costOptions, costsAsked]);
  const panelReady = panel === "weights" || (panel === "costs" && costOptions !== null);
  useEffect(() => { if (!panelReady) setPanel(settings); }, [panelReady, settings]);
  const onPanelFolded = useCallback(() => setPanel(null), []);
  const settingsButton = (id: "weights" | "costs", inUse: boolean) => (
    <button type="button" className={inUse ? "btn on" : "btn"} aria-expanded={settings === id} aria-controls="settings"
            onClick={() => setSettings(settings === id ? null : id)}>
      {t[id].open}
    </button>
  );
  const categoryNames = useMemo(() => Object.fromEntries(categories.map((c) => [c.id, c.name])), [categories]);

  // While the comparison closes it keeps showing what it showed last, whatever changed on the page.
  const tableOpen = comparing && compareIds.length >= 2 && missing !== "drop";
  const [tableKept, setTableKept] = useState(false);
  const onFolded = useCallback(() => setTableKept(false), []);
  useEffect(() => { if (tableOpen) setTableKept(true); }, [tableOpen]);
  const lastTable = useRef<Omit<ComponentProps<typeof CompareTable>, "open" | "onFolded"> | null>(null);
  if (tableOpen) {
    lastTable.current = {
      ids: compareIds, criteria: current?.criteria ?? [], personal, products, detailed, onDetailed: setDetailed,
      link: shareUrl(window.location.href, { category, compareIds, detailed, weights, costs }),
      onClose: () => setComparing(false), onMissing,
    };
  }

  return (
    <div className={compareIds.length ? "app has-tray" : "app"}>
      <SiteHeader
        categories={categories}
        category={nextCategory ?? category}
        query={filter.query}
        onCategory={openCategory}
        onQuery={(query) => setFilter({ ...filter, query })}
        onHelp={() => setGuideTab("start")}
      />

      <div className={changing ? "content leaving" : "content"}>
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
        {current && panelReady && (
          <Unfold key={panel} open={settings === panel} onFolded={onPanelFolded} by="translate">
            {panel === "weights"
              ? <WeightPanel category={current} weights={weights} onApply={setWeights} />
              : <CostPanel category={current.id} options={costOptions!} costs={costs} onApply={setCosts} />}
          </Unfold>
        )}

        {missing === "told" && <p className="error" role="status">{t.compare.missing}</p>}
        {(tableOpen || tableKept) && lastTable.current && (
          <CompareTable {...lastTable.current} open={tableOpen} onFolded={onFolded} />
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
          {shown ? (
            <ProductDetailPanel key={shown} ref={side} id={shown} leaving={leaving} names={names} personal={personal} onClose={() => setSelected(null)} onOpen={openProduct} />
          ) : (
            <Intro ref={side} leaving={leaving} onHowToRead={() => setGuideTab("reading")} />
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
        selected={compareIds.flatMap((id) => products.find((p) => p.id === id) ?? [])}
        listed={products}
        weights={weights ?? Object.fromEntries((current?.criteria ?? []).map((c) => [c.id, c.weight]))}
        years={current?.lifetime_years ?? 0}
        onOpenProduct={openProduct}
        onToggleCompare={toggleFromChat}
        onCompare={compareFromChat}
      />

      {switching && (
        <CategorySwitch key={switching.id} kind={switching.kind} name={categoryNames[switching.id] ?? ""}
                        count={categories.find((c) => c.id === switching.id)?.product_count}
                        ready={!changing && category === switching.id} onClosed={endSwitch} />
      )}

      <GuideDrawer
        open={guideTab !== null}
        tab={guideTab ?? "start"}
        category={current}
        products={products}
        onTab={setGuideTab}
        onClose={closeGuide}
      />
    </div>
  );
}
