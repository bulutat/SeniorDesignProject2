// Small inline icons for the assistant, drawn here so no icon font is loaded from another site.
// All are decorative: the buttons that hold them carry their own accessible names.
const base = {
  width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
  strokeWidth: 2, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true,
};

export const ChatIcon = () => (
  <svg {...base} width={26} height={26}><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-4.6A8 8 0 1 1 21 12Z" /></svg>
);
export const BotIcon = () => (
  <svg {...base} width={22} height={22}>
    <rect x="4" y="8" width="16" height="11" rx="3" /><path d="M12 4v4M9 13h.01M15 13h.01M2 13v2M22 13v2" />
  </svg>
);
export const SparkIcon = () => (
  <svg {...base} width={16} height={16}><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z" /></svg>
);
export const RefreshIcon = () => (
  <svg {...base}><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7" /></svg>
);
export const CloseIcon = () => <svg {...base}><path d="M6 6l12 12M18 6 6 18" /></svg>;
export const SendIcon = () => <svg {...base}><path d="M12 19V5M5 12l7-7 7 7" /></svg>;
export const BoltIcon = () => <svg {...base} width={18} height={18}><path d="M13 2 4 14h7l-1 8 9-12h-7Z" /></svg>;
export const StarIcon = () => (
  <svg {...base} width={18} height={18} fill="currentColor" stroke="none">
    <path d="m12 3 2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8Z" />
  </svg>
);
export const CompareIcon = () => (
  <svg {...base} width={18} height={18}><path d="M7 4 3 8l4 4M3 8h14M17 12l4 4-4 4M21 16H7" /></svg>
);
export const SavingsIcon = () => (
  <svg {...base} width={18} height={18}>
    <path d="M19 10c0-3.3-3.1-6-7-6S5 6.7 5 10c0 1.9 1 3.6 2.6 4.7L8 18h3v-2h2v2h3l.4-3.3A6 6 0 0 0 19 10Z" />
    <path d="M10 8h4" />
  </svg>
);
export const LeafIcon = () => (
  <svg {...base} width={14} height={14}><path d="M5 19c0-9 6-14 15-14 0 9-5 15-14 15M5 19l7-7" /></svg>
);
