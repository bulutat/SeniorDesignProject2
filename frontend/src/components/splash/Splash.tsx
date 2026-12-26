import { useEffect, useRef, useState } from "react";
import { useI18n } from "../../i18n";
import { noMotion } from "../../motion";
import { hasWebGL } from "../../scene3d/webgl";

const SEEN_KEY = "greenchoice.splash";
const SHOW_MS = 4500;
const LEAVE_MS = 500; // as long as the fade-out in styles/splash.css

// Once per browser tab. Not for people who asked for less motion, not without WebGL, and not when the
// address already says what to show (a shared comparison).
function wanted(): boolean {
  if (noMotion() || window.location.search) return false;
  try {
    if (sessionStorage.getItem(SEEN_KEY)) return false;
  } catch {
    return false; // no storage: showing it on every load would be worse than never
  }
  return hasWebGL();
}

export default function Splash() {
  const { t } = useI18n();
  const [state, setState] = useState<"open" | "leaving" | "closed">(() => (wanted() ? "open" : "closed"));
  const dialog = useRef<HTMLDialogElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const open = state !== "closed";

  useEffect(() => {
    if (!open) return;
    try {
      sessionStorage.setItem(SEEN_KEY, "1");
    } catch {
      // full or blocked storage: it is shown again next time
    }
    dialog.current?.showModal();
    let stop: (() => void) | undefined;
    let gone = false;
    // three.js is large, so it is loaded only when the scene is shown.
    import("./scene")
      .then(({ startScene }) => {
        if (!gone && stage.current) stop = startScene(stage.current);
      })
      .catch(() => setState("closed"));
    const timer = window.setTimeout(() => setState("leaving"), SHOW_MS);
    return () => {
      gone = true;
      window.clearTimeout(timer);
      stop?.();
    };
  }, [open]);

  useEffect(() => {
    if (state !== "leaving") return;
    const timer = window.setTimeout(() => setState("closed"), LEAVE_MS);
    return () => window.clearTimeout(timer);
  }, [state]);

  if (!open) return null;
  return (
    <dialog
      ref={dialog}
      className={state === "leaving" ? "splash leaving" : "splash"}
      aria-labelledby="splash-title"
      onCancel={(e) => { e.preventDefault(); setState("leaving"); }}
      onClose={(e) => { if (!e.currentTarget.open) setState("closed"); }}
    >
      <div ref={stage} className="splash-scene" aria-hidden="true" />
      <div className="splash-words">
        <strong id="splash-title">GreenChoice</strong>
        <p>{t.splash.tagline}</p>
      </div>
      <button type="button" className="splash-skip" autoFocus onClick={() => setState("leaving")}>
        {t.splash.skip}
      </button>
    </dialog>
  );
}
