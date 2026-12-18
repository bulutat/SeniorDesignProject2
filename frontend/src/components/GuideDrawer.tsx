import { useEffect, useRef } from "react";
import { useI18n } from "../i18n";
import type { Category } from "../types";
import { GuideIcon } from "./guide/icons";
import { GUIDE_TABS, type GuideTab } from "./guide/sections";

interface Props {
  open: boolean;
  tab: GuideTab;
  category: Category | undefined;
  onTab: (tab: GuideTab) => void;
  onClose: () => void;
}

// Side panel with the user guide (layout after the team's Stitch design). Closes with Esc, the close
// buttons or a click on the backdrop; focus moves into the panel on open and back to the element
// that opened it on close.
export default function GuideDrawer({ open, tab, category, onTab, onClose }: Props) {
  const { t } = useI18n();
  const panel = useRef<HTMLDivElement>(null);
  const body = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const opener = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    document.body.classList.add("no-scroll");
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.classList.remove("no-scroll");
      opener?.focus();
    };
  }, [open, onClose]);

  useEffect(() => { body.current?.scrollTo?.({ top: 0 }); }, [tab]);

  if (!open) return null;
  const index = GUIDE_TABS.findIndex((g) => g.id === tab);
  const current = GUIDE_TABS[index];
  const Current = current.Body;
  // The footer leads on to the next section; from the last one it goes back to the first.
  const last = index === GUIDE_TABS.length - 1;
  const following = GUIDE_TABS[last ? 0 : index + 1];

  return (
    <div className="guide-backdrop" onClick={onClose}>
      <div
        className="guide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="guide-title"
        tabIndex={-1}
        ref={panel}
        onClick={(e) => e.stopPropagation()}
      >
        <header className="guide-head">
          <span className="guide-tile soft" aria-hidden="true"><GuideIcon name="book" size={22} /></span>
          <div className="guide-head-text">
            <div className="guide-title-row">
              <h2 id="guide-title">{t.guide.title}</h2>
              <span className="guide-badge"><GuideIcon name={current.icon} size={14} />{t.guide.tabs[tab]}</span>
            </div>
            <p>{t.guide.subtitles[tab]}</p>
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
        <div className="guide-body" role="tabpanel" id="guide-panel" aria-labelledby={`guide-tab-${tab}`} ref={body}>
          <Current category={category} />
        </div>
        <footer className="guide-foot">
          <button className="guide-btn" aria-label={t.guide.goTo(t.guide.tabs[following.id])}
                  onClick={() => onTab(following.id)}>
            {last && <GuideIcon name="arrowLeft" size={18} />}
            {t.guide.tabs[following.id]}
            {!last && <GuideIcon name="arrowRight" size={18} />}
          </button>
          <button className="guide-btn primary" onClick={onClose}>
            <GuideIcon name="check" size={18} />{t.guide.done}
          </button>
        </footer>
      </div>
    </div>
  );
}
