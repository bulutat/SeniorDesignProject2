import { useCallback, useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";

// One speed for everything that slides, and one for everything that fades out before a change.
export const SLIDE_MS = 900;
export const FADE_OUT_MS = 300; // as long as the fade-out animations in the styles

export const noMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// How much is open (0 to 1) when a movement stops before its end, so that the next one starts there.
export function partOpen(moving: Animation, from: number, to: number): number {
  if (moving.playState === "finished") return to; // also when onfinish has not run yet
  const progress = moving.effect?.getComputedTiming().progress;
  return progress == null ? from : from + (to - from) * progress;
}

const SHADOW = 56; // px: the panel goes this much further, until its shadow is off the screen too

// A side panel that comes in from the right and goes back there. Returns whether it is on the page:
// it stays until it is completely out. With `shade`, the ::before of that element darkens the page.
export function useSlide(open: boolean, panel: RefObject<HTMLElement>, shade?: RefObject<HTMLElement>): boolean {
  const [kept, setKept] = useState(false);
  const part = useRef(0);
  useLayoutEffect(() => {
    const el = panel.current;
    if (noMotion() || !el) return setKept(open);
    if (open) setKept(true);
    const from = part.current;
    const to = open ? 1 : 0;
    const timing: KeyframeAnimationOptions =
      { duration: SLIDE_MS, easing: "ease-in-out", fill: open ? "none" : "forwards" };
    const at = (p: number) => ({ transform: `translateX(calc((100% + ${SHADOW}px) * ${1 - p}))` });
    const moving = [el.animate([at(from), at(to)], timing)];
    if (shade?.current) {
      moving.push(shade.current.animate([{ opacity: from }, { opacity: to }], { ...timing, pseudoElement: "::before" }));
    }
    moving[0].onfinish = () => {
      part.current = to;
      if (!open) setKept(false);
    };
    return () => {
      part.current = partOpen(moving[0], from, to);
      moving.forEach((m) => m.cancel());
    };
  }, [open, panel, shade]);
  return open || kept;
}

// Shows a new value only after the old one has faded out. `before` is the value shown previously
// (undefined at first), so the caller knows what has to fade in.
export function useFade<T>(value: T) {
  const latest = useRef(value);
  latest.current = value;
  const [shown, setShown] = useState(value);
  const [before, setBefore] = useState<T | undefined>(undefined);
  const leaving = value !== shown;
  useEffect(() => {
    if (!leaving) return;
    const timer = window.setTimeout(() => {
      setBefore(shown);
      setShown(latest.current); // it can have changed again in the meantime
    }, noMotion() ? 0 : FADE_OUT_MS);
    return () => window.clearTimeout(timer);
  }, [leaving, shown]);
  const settle = useCallback(() => setBefore(undefined), []); // nothing is new any more
  return { shown, leaving, before, settle };
}
