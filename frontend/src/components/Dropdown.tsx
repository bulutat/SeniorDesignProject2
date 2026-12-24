import { useEffect, useId, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";

const LEAVE_MS = 150; // the pointer may slip out for a moment without closing the menu

interface Props<T extends string> {
  label: string; // for screen readers; the button shows the chosen option
  value: T;
  options: { value: T; text: string; lang?: string }[]; // lang: when the text is in another language
  onChange: (value: T) => void;
  className?: string;
  icon?: ReactNode; // before the text of the button
}

// A menu that opens under its button when the mouse is over it, or on a click, a touch or a key.
// The options slide out from behind one another and back (styles/page.css, .dropdown).
export default function Dropdown<T extends string>({ label, value, options, onChange, className = "", icon }: Props<T>) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0); // the option that Enter would choose
  const id = useId();
  const timer = useRef<number>();
  const chosen = Math.max(0, options.findIndex((o) => o.value === value));

  useEffect(() => () => window.clearTimeout(timer.current), []);
  // A touch elsewhere closes it too: phones do not always move the focus.
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (e: PointerEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open]);

  const show = () => {
    window.clearTimeout(timer.current);
    if (!open) setActive(chosen);
    setOpen(true);
  };
  const hide = (wait = 0) => {
    window.clearTimeout(timer.current);
    if (wait) timer.current = window.setTimeout(() => setOpen(false), wait);
    else setOpen(false);
  };
  const choose = (index: number) => {
    if (options[index].value !== value) onChange(options[index].value);
    hide();
  };
  const onKeyDown = (e: KeyboardEvent) => {
    const last = options.length - 1;
    const move: Record<string, number> = {
      ArrowDown: Math.min(active + 1, last), ArrowUp: Math.max(active - 1, 0), Home: 0, End: last,
    };
    if (e.key in move) {
      e.preventDefault();
      if (open) setActive(move[e.key]);
      else show();
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (open) choose(active);
      else show();
    } else if (e.key === "Escape" && open) {
      hide();
    }
  };

  return (
    <div
      ref={box}
      className={`dropdown ${open ? "open" : ""} ${className}`}
      style={{ "--count": options.length } as CSSProperties}
      onPointerEnter={(e) => e.pointerType === "mouse" && show()}
      onPointerLeave={(e) => e.pointerType === "mouse" && hide(LEAVE_MS)}
    >
      <button
        type="button" role="combobox" aria-label={label} aria-haspopup="listbox" aria-expanded={open}
        aria-controls={`${id}-list`} aria-activedescendant={open ? `${id}-${active}` : undefined}
        // The mouse has opened it already, so its click must not close it again.
        onPointerUp={(e) => (e.pointerType !== "mouse" && open ? hide() : show())}
        onKeyDown={onKeyDown}
        onBlur={() => hide()}
      >
        {icon}
        {/* Every text lies in the same cell, so the button is as wide as its longest option. */}
        <span className="dropdown-text">
          {options.map((o, i) => <span key={o.value} lang={o.lang} aria-hidden={i !== chosen}>{o.text}</span>)}
        </span>
        <svg className="dropdown-arrow" viewBox="0 0 12 8" width="12" height="8" aria-hidden="true">
          <path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" />
        </svg>
      </button>
      <ul id={`${id}-list`} role="listbox" aria-label={label}>
        {options.map((o, i) => (
          <li
            key={o.value} lang={o.lang} id={`${id}-${i}`} role="option" aria-selected={i === chosen}
            className={i === active ? "active" : undefined} style={{ "--i": i } as CSSProperties}
            onPointerDown={(e) => e.preventDefault()} // the focus stays on the button
            onPointerMove={() => i !== active && setActive(i)}
            onClick={() => choose(i)}
          >
            {o.text}
          </li>
        ))}
      </ul>
    </div>
  );
}
