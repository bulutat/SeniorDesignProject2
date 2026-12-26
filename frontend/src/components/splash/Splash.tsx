import { useEffect, useState } from "react";
import { useI18n } from "../../i18n";
import { noMotion } from "../../motion";
import { hasWebGL } from "../../scene3d/webgl";
import SceneDialog from "../SceneDialog";

const SEEN_KEY = "greenchoice.splash";
const SHOW_MS = 4500;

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

const loadScene = () => import("./scene").then((m) => m.startScene);

export default function Splash() {
  const { t } = useI18n();
  const [open, setOpen] = useState(wanted);

  useEffect(() => {
    if (!open) return;
    try {
      sessionStorage.setItem(SEEN_KEY, "1");
    } catch {
      // full or blocked storage: it is shown again next time
    }
  }, [open]);

  if (!open) return null;
  return (
    <SceneDialog className="splash" labelledBy="splash-title" load={loadScene} showMs={SHOW_MS}
                 skipLabel={t.splash.skip} onClosed={() => setOpen(false)}>
      <div className="splash-words">
        <strong id="splash-title">GreenChoice</strong>
        <p>{t.splash.tagline}</p>
      </div>
    </SceneDialog>
  );
}
