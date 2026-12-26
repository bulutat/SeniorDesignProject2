import { useCallback } from "react";
import { useI18n } from "../../i18n";
import type { SceneKind } from "../../switchScene";
import SceneDialog from "../SceneDialog";

const SHOW_MS = 1800;
const MAX_MS = 6000;

interface Props {
  kind: SceneKind;
  name: string; // the category, in the interface language
  count: number | undefined; // its products
  ready: boolean; // the new list is on the page
  onClosed: () => void;
}

// Shown over the page while it changes to the other category.
export default function CategorySwitch({ kind, name, count, ready, onClosed }: Props) {
  const { t } = useI18n();
  const load = useCallback(() => import("./scene").then((m) => m.startSwitch(kind)), [kind]);
  return (
    <SceneDialog className={`splash switch ${kind}`} labelledBy="switch-title" load={load} showMs={SHOW_MS}
                 maxMs={MAX_MS} ready={ready} closeOnClick skipLabel={t.splash.skip} onClosed={onClosed}>
      <div className="splash-words">
        <strong id="switch-title">{name}</strong>
        <p>{count === undefined ? "" : `${t.switching.count(count)} `}{t.switching[kind]}</p>
      </div>
    </SceneDialog>
  );
}
