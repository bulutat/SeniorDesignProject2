import { useI18n } from "../i18n";

// The three things a score is made of, running into it. `y` is the height of the row.
const SOURCES = [
  { id: "price", y: 18, path: "M112 18C164 18 172 55 222 55",
    icon: "M-6-6h6l6 6-6 6-6-6zM-3-3h.01" },
  { id: "energy", y: 55, path: "M112 55L222 55", icon: "M1-7l-6 8h4l-1 6 7-9h-4z" },
  { id: "reviews", y: 92, path: "M112 92C164 92 172 55 222 55",
    icon: "M-6-5h12v8h-6l-4 4v-4h-2z" },
] as const;

const RING = 2 * Math.PI * 29;
// Shares of the ring, in the colours of the score strips. The picture does not show the real weights.
const ARCS = [["price", 0, 0.34], ["energy", 0.34, 0.33], ["reviews", 0.67, 0.33]] as const;

export default function IntroFlow() {
  const f = useI18n().t.intro.flow;
  return (
    <svg className="intro-flow" viewBox="0 0 300 112" role="img" aria-label={f.alt}>
      {SOURCES.map((s, i) => (
        <g key={s.id}>
          <path className="wire" d={s.path} />
          <path className={`pulse ${s.id}`} d={s.path} pathLength={100} style={{ animationDelay: `${1 + i * 1.5}s` }} />
          <circle className={`dot ${s.id}`} cx="16" cy={s.y} r="13" />
          <path className="glyph" d={s.icon} transform={`translate(16 ${s.y})`} />
          <text x="36" y={s.y + 4}>{f[s.id]}</text>
        </g>
      ))}
      <circle className="halo" cx="256" cy="55" r="34" />
      {ARCS.map(([name, start, share]) => (
        <circle key={name} className={`arc ${name}`} cx="256" cy="55" r="29" transform="rotate(-90 256 55)"
                strokeDasharray={`${RING * share - 2} ${RING}`} strokeDashoffset={-RING * start} />
      ))}
      <text className="result" x="256" y="59">{f.score}</text>
    </svg>
  );
}
