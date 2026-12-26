import { useEffect, useLayoutEffect, useRef } from "react";
import { useI18n } from "../i18n";
import { useFade, useSlide } from "../motion";
import { GuideIcon } from "./guide/icons";
import { GUIDE_TABS, type GuideData, type GuideTab } from "./guide/sections";

interface Props extends GuideData {
  open: boolean;
  tab: GuideTab;
  onTab: (tab: GuideTab) => void;
  onClose: () => void;
}

// Side panel with the user guide (layout after the team's Stitch design). Closes with Esc, the close
// buttons or a click on the backdrop; focus moves into the panel on open and back to the element
// that opened it on close.
export default function GuideDrawer({ open, tab: asked, category, products, onTab, onClose }: Props) {
  const panel = useRef<HTMLDivElement>(null);
  const backdrop = useRef<HTMLDivElement>(null);
  const present = useSlide(open, panel, backdrop);
  const lastTab = useRef(asked); // while it slides out it keeps showing the same section
  if (open) lastTab.current = asked;
  const tab = lastTab.current;

  useEffect(() => {
    if (!open) return;
    const opener = document.activeElement as HTMLElement | null;
    panel.current?.focus({ preventScroll: true });
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      opener?.focus();
    };
  }, [open, onClose]);

  useEffect(() => {
    if (!present) return;
    document.body.classList.add("no-scroll");
    return () => document.body.classList.remove("no-scroll");
  }, [present]);

  if (!present) return null;
  return (
    <div ref={backdrop} className={open ? "guide-backdrop" : "guide-backdrop leaving"} onClick={onClose}>
      <div
        className="guide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="guide-title"
        tabIndex={-1}
        ref={panel}
        onClick={(e) => e.stopPropagation()}
      >
        <GuideContent tab={tab} category={category} products={products} onTab={onTab} onClose={onClose} />
      </div>
    </div>
  );
}

// The chosen tab is marked at once; what belongs to the old section fades out before the new one
// fades in. A component of its own, so a guide that is opened again starts without a fade.
function GuideContent({ tab, category, products, onTab, onClose }: Omit<Props, "open">) {
  const { t } = useI18n();
  const body = useRef<HTMLDivElement>(null);
  const { shown, leaving, before } = useFade(tab);
  const fade = leaving ? "fade-out" : before !== undefined ? "fade-in" : "";
  useLayoutEffect(() => { body.current?.scrollTo?.({ top: 0 }); }, [shown]);

  const index = GUIDE_TABS.findIndex((g) => g.id === shown);
  const current = GUIDE_TABS[index];
  const Current = current.Body;
  // The footer leads on to the next section; from the last one it goes back to the first.
  const last = index === GUIDE_TABS.length - 1;
  const following = GUIDE_TABS[last ? 0 : index + 1];

  return (
    <>
      <header className="guide-head">
        <span className="guide-tile soft" aria-hidden="true"><GuideIcon name="book" size={22} /></span>
        <div className="guide-head-text">
          <div className="guide-title-row">
            <h2 id="guide-title">{t.guide.title}</h2>
            <span className={`guide-badge ${fade}`}><GuideIcon name={current.icon} size={14} />{t.guide.tabs[shown]}</span>
          </div>
          <p className={fade}>{t.guide.subtitles[shown]}</p>
        </div>
        <button className="guide-close" aria-label={t.guide.close} onClick={onClose}>
          <GuideIcon name="close" />
        </button>
      </header>
      <nav className="guide-tabs" role="tablist" aria-label={t.guide.sections}>
        {GUIDE_TABS.map((g) => (
          <button
            key={g.id}
            role="tab"
            id={`guide-tab-${g.id}`}
            aria-selected={g.id === tab}
            aria-controls="guide-panel"
            className={g.id === tab ? "active" : undefined}
            onClick={() => onTab(g.id)}
          >
            <GuideIcon name={g.icon} size={18} />
            {t.guide.tabs[g.id]}
          </button>
        ))}
      </nav>
      <div className="guide-body" role="tabpanel" id="guide-panel" aria-labelledby={`guide-tab-${shown}`} ref={body}>
        <div className={fade}><Current category={category} products={products} /></div>
      </div>
      <footer className="guide-foot">
        <button className={`guide-btn ${fade}`} aria-label={t.guide.goTo(t.guide.tabs[following.id])}
                onClick={() => onTab(following.id)}>
          {last && <GuideIcon name="arrowLeft" size={18} />}
          {t.guide.tabs[following.id]}
          {!last && <GuideIcon name="arrowRight" size={18} />}
        </button>
        <button className="guide-btn primary" onClick={onClose}>
          <GuideIcon name="check" size={18} />{t.guide.done}
        </button>
      </footer>
    </>
  );
}
