import { useId } from "react";

// The assistant's mark: a leaf whose veins are circuit traces, with light running from the stem to
// their ends. Decoration only; still for people who asked for less motion (styles/mark.css).
const LEAF = "M14 50C8 28 26 8 56 8C56 38 36 56 14 50Z";
const RIB = "M9 56L14 50L46 18";
// Each trace leaves the middle vein and ends in a node. `after` is when the light gets there.
const VEINS = [
  { d: "M22 42V30L20 28", node: [20, 28], after: 0.35 },
  { d: "M26 38H35L38 41", node: [38, 41], after: 0.5 },
  { d: "M31 33V22L34 19", node: [34, 19], after: 0.65 },
  { d: "M36 28H45L47 30", node: [47, 30], after: 0.8 },
] as const;
// Around the large mark: the network goes on beyond the leaf.
const OUTSIDE = [
  { d: "M20 28L6 20", node: [6, 20], after: 0.75 },
  { d: "M34 19L30 4", node: [30, 4], after: 1.05 },
  { d: "M47 30L60 40", node: [60, 40], after: 1.2 },
] as const;

interface Props {
  className?: string;
  network?: boolean; // the nodes around the leaf, for the large mark
}

export default function LeafMark({ className, network }: Props) {
  const fill = useId();
  const traces = network ? [...VEINS, ...OUTSIDE] : VEINS;
  return (
    <svg className={className ? `leaf-mark ${className}` : "leaf-mark"} viewBox="0 0 64 64" aria-hidden="true">
      <linearGradient id={fill} x1="0" y1="1" x2="1" y2="0">
        <stop offset="0" className="from" />
        <stop offset="1" className="to" />
      </linearGradient>
      <path className="blade" d={LEAF} fill={`url(#${fill})`} />
      {network && OUTSIDE.map((v) => <path key={v.d} className="link" d={v.d} />)}
      <path className="trace" d={RIB} />
      {VEINS.map((v) => <path key={v.d} className="trace" d={v.d} />)}
      <path className="light" d={RIB} pathLength={100} />
      {traces.map((v) => (
        <path key={v.d} className="light" d={v.d} pathLength={100} style={{ animationDelay: `${v.after}s` }} />
      ))}
      {traces.map((v) => (
        <circle key={v.d} className="node" cx={v.node[0]} cy={v.node[1]} r="2.6" style={{ animationDelay: `${v.after}s` }} />
      ))}
      <circle className="node" cx="46" cy="18" r="3.2" style={{ animationDelay: "0.9s" }} />
    </svg>
  );
}
