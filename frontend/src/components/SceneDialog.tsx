import { useEffect, useRef, useState, type ReactNode } from "react";

const LEAVE_MS = 500; // as long as the fade-out in styles/splash.css

export type StartScene = (host: HTMLElement) => () => void;

interface Props {
  className: string;
  labelledBy: string;
  load: () => Promise<StartScene>; // imports three.js, which is large, only when a scene is shown
  showMs: number;
  maxMs?: number; // closes even when not ready
  ready?: boolean; // what is behind the dialog can be shown
  closeOnClick?: boolean; // a click anywhere closes, not only the button
  skipLabel: string;
  onClosed: () => void;
  children: ReactNode;
}

// A full-screen scene with a few words over it. It closes by itself, with Esc or with its button.
export default function SceneDialog(props: Props) {
  const { className, labelledBy, load, showMs, maxMs = showMs, ready = true, closeOnClick, skipLabel, onClosed, children } = props;
  const [shownEnough, setShownEnough] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const closed = useRef(onClosed);
  closed.current = onClosed;
  const loader = useRef(load);

  useEffect(() => {
    dialog.current?.showModal();
    let stop: (() => void) | undefined;
    let gone = false;
    loader.current()
      .then((start) => {
        if (!gone && stage.current) stop = start(stage.current);
      })
      .catch(() => setLeaving(true));
    const enough = window.setTimeout(() => setShownEnough(true), showMs);
    const tooLong = window.setTimeout(() => setLeaving(true), maxMs);
    return () => {
      gone = true;
      window.clearTimeout(enough);
      window.clearTimeout(tooLong);
      stop?.();
    };
  }, [showMs, maxMs]);

  useEffect(() => { if (shownEnough && ready) setLeaving(true); }, [shownEnough, ready]);

  useEffect(() => {
    if (!leaving) return;
    const timer = window.setTimeout(() => {
      dialog.current?.close(); // gives the focus back to where it was
      closed.current();
    }, LEAVE_MS);
    return () => window.clearTimeout(timer);
  }, [leaving]);

  return (
    <dialog
      ref={dialog}
      className={leaving ? `${className} leaving` : className}
      aria-labelledby={labelledBy}
      onClick={closeOnClick ? () => setLeaving(true) : undefined}
      onCancel={(e) => { e.preventDefault(); setLeaving(true); }}
      onClose={(e) => { if (!e.currentTarget.open) closed.current(); }}
    >
      <div ref={stage} className="splash-scene" aria-hidden="true" />
      {children}
      <button type="button" className="splash-skip" autoFocus onClick={() => setLeaving(true)}>
        {skipLabel}
      </button>
    </dialog>
  );
}
