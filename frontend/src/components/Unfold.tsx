import { useLayoutEffect, useRef, type ReactNode } from "react";
import { SLIDE_MS, noMotion, partOpen } from "../motion";

interface Props {
  open: boolean;
  onFolded: () => void; // closed completely: the page can take it away
  // What moves the page below. Two of these on one page need different ones, to move it independently.
  by?: "transform" | "translate";
  children: ReactNode;
}

// Opens its content downwards and closes it upwards; what is below slides along with it.
// The page is laid out once, at its full size, and only shifted after that: the browser can do this
// without computing the page again for every frame, so it stays smooth above a list of 200 products.
export default function Unfold({ open, onFolded, by = "transform", children }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const inside = useRef<HTMLDivElement>(null);
  const part = useRef(0); // how much is open, 0 to 1: closing can begin before the opening is finished
  useLayoutEffect(() => {
    const el = box.current;
    if (!el || !inside.current) return;
    if (noMotion()) {
      if (!open) onFolded();
      return;
    }
    const height = el.offsetHeight;
    const gap = parseFloat(getComputedStyle(el.parentElement!).rowGap) || 0; // the page's space below it
    const from = part.current;
    const to = open ? 1 : 0;
    const slide = (target: Element, property: "transform" | "translate", closed: number) => {
      const at = (p: number) => {
        const y = `${closed * (1 - p)}px`;
        return { [property]: property === "transform" ? `translateY(${y})` : `0 ${y}` };
      };
      return target.animate([at(from), at(to)],
        { duration: SLIDE_MS, easing: "ease-in-out", fill: open ? "none" : "forwards" });
    };
    // The box moves down from behind what is above it and its content moves against it, so the content
    // stands still while the edge of the box uncovers it.
    const moving = [slide(el, by, -height), slide(inside.current, by, height)];
    for (let next = el.nextElementSibling; next; next = next.nextElementSibling) {
      moving.push(slide(next, by, -height - gap));
    }
    el.classList.add("unfolding");
    moving[0].onfinish = () => {
      part.current = to;
      if (open) el.classList.remove("unfolding");
      else onFolded();
    };
    return () => {
      part.current = partOpen(moving[0], from, to);
      moving.forEach((m) => m.cancel());
      el.classList.remove("unfolding");
    };
  }, [open, onFolded, by]);
  return <div ref={box}><div ref={inside}>{children}</div></div>;
}
