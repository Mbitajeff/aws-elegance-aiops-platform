/**
 * Hand-drawn product illustrations, used until a product has a photo.
 * Pure SVG: no network, no image files, sharp at any size.
 */
type Props = { art: string; hex: string; colour: string; label: string; className?: string };

function shade(hex: string, amt: number): string {
  const n = parseInt(hex.slice(1), 16);
  const ch = (s: number) => Math.max(0, Math.min(255, ((n >> s) & 255) + amt));
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

function pattern(colour: string): "dots" | "zigzag" | "check" | "kente" | null {
  const c = colour.toLowerCase();
  if (c.includes("kente")) return "kente";
  if (c.includes("check")) return "check";
  if (c.includes("ochre")) return "zigzag";
  if (c.includes("print")) return "dots";
  return null;
}

const HANGER = (
  <g stroke="#8a7a5c" strokeWidth="3" fill="none" strokeLinecap="round">
    <path d="M150 34 q0 -14 12 -14 q12 0 10 12 q-2 8 -22 16" />
    <path d="M150 48 L92 72 h116 Z" />
  </g>
);

const SHAPES: Record<string, (fill: string, dark: string, light: string) => React.ReactNode> = {
  gown: (f, d, l) => (
    <>
      {HANGER}
      <path d="M118 72 q32 18 64 0 l8 70 q-4 10 -14 14 l40 196 q-40 22 -132 14 q-14 -4 -16 -10 l40 -200 q-10 -4 -14 -14 Z" fill={f} />
      <path d="M126 150 q24 10 48 0 l-4 10 q-20 8 -40 0 Z" fill={d} />
      <path d="M150 160 q-6 100 -36 186" stroke={d} strokeWidth="2" fill="none" opacity=".5" />
      <path d="M170 162 q10 90 34 180" stroke={l} strokeWidth="3" fill="none" opacity=".35" />
    </>
  ),
  dress: (f, d, l) => (
    <>
      {HANGER}
      <path d="M116 72 q34 30 68 0 l14 30 -14 14 6 40 q34 60 46 138 q-80 22 -172 0 q12 -78 46 -138 l6 -40 -14 -14 Z" fill={f} />
      <path d="M124 154 h52 l2 12 h-56 Z" fill={d} />
      <path d="M118 72 l64 82" stroke={d} strokeWidth="2" opacity=".45" />
      <path d="M176 172 q18 60 24 116" stroke={l} strokeWidth="3" fill="none" opacity=".35" />
    </>
  ),
  suit: (f, d, l) => (
    <>
      {HANGER}
      <path d="M100 74 l38 -4 12 40 12 -40 38 4 22 40 -6 130 h-44 l-22 -40 -22 40 h-44 l-6 -130 Z" fill={f} />
      <path d="M138 70 l12 40 -24 60 -14 -96 Z M162 70 l-12 40 24 60 14 -96 Z" fill={d} />
      <path d="M126 252 h-26 l6 110 h26 Z M174 252 h26 l-6 110 h-26 Z" fill={d} />
      <circle cx="150" cy="190" r="4" fill={l} />
      <circle cx="150" cy="210" r="4" fill={l} />
    </>
  ),
  blazer: (f, d, l) => (
    <>
      {HANGER}
      <path d="M96 76 l42 -6 12 42 12 -42 42 6 26 42 -8 170 h-72 l-12 -8 -12 8 h-58 l-8 -170 Z" fill={f} />
      <path d="M138 70 l12 42 -26 70 -16 -108 Z M162 70 l-12 42 26 70 16 -108 Z" fill={d} />
      <circle cx="150" cy="200" r="4.5" fill={l} />
      <circle cx="150" cy="226" r="4.5" fill={l} />
      <path d="M110 230 h26" stroke={d} strokeWidth="3" />
    </>
  ),
  skirt: (f, d) => (
    <>
      <path d="M112 90 h76 v18 h-76 Z" fill={d} />
      <path d="M112 108 h76 l46 230 q-84 18 -168 0 Z" fill={f} />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <path key={i} d={`M${122 + i * 12} 110 L${92 + i * 24} 340`} stroke={d} strokeWidth="2" opacity=".55" />
      ))}
    </>
  ),
  kaftan: (f, d, l) => (
    <>
      {HANGER}
      <path d="M118 72 q32 16 64 0 l78 40 -16 40 -46 -12 12 210 q-60 14 -120 0 l12 -210 -46 12 -16 -40 Z" fill={f} />
      <path d="M136 78 q14 40 28 0 l-4 60 h-20 Z" fill={d} />
      <path d="M128 92 h44" stroke={l} strokeWidth="6" opacity=".6" />
    </>
  ),
  coat: (f, d, l) => (
    <>
      {HANGER}
      <path d="M100 74 l40 -4 10 30 10 -30 40 4 30 46 -16 230 h-128 l-16 -230 Z" fill={f} />
      <path d="M140 70 l10 30 -22 90 -18 -114 Z M160 70 l-10 30 22 90 18 -114 Z" fill={d} />
      <path d="M90 200 h120 v12 h-120 Z" fill={d} />
      <path d="M150 200 l-10 60 M150 200 l10 60" stroke={d} strokeWidth="4" />
      <circle cx="132" cy="236" r="4" fill={l} />
      <circle cx="168" cy="236" r="4" fill={l} />
    </>
  ),
  shirt: (f, d) => (
    <>
      {HANGER}
      <path d="M108 74 l30 -4 12 14 12 -14 30 4 48 50 -22 26 -26 -20 4 182 h-92 l4 -182 -26 20 -22 -26 Z" fill={f} stroke={d} strokeWidth="1.5" />
      <path d="M138 70 l12 14 -14 18 -10 -26 Z M162 70 l-12 14 14 18 10 -26 Z" fill={d} opacity=".5" />
      {[110, 140, 170, 200, 230, 260].map((y) => (
        <circle key={y} cx="150" cy={y} r="3" fill={d} />
      ))}
    </>
  ),
  jumpsuit: (f, d) => (
    <>
      {HANGER}
      <path d="M112 72 l26 -2 12 20 12 -20 26 2 24 40 -14 10 -4 70 10 170 h-44 l-10 -150 -10 150 h-44 l10 -170 -4 -70 -14 -10 Z" fill={f} />
      <path d="M120 180 h60 v10 h-60 Z" fill={d} />
      <path d="M132 120 h20 v24 h-20 Z" fill={d} opacity=".5" />
    </>
  ),
  clutch: (f, d, l) => (
    <>
      <path d="M96 150 q54 -70 108 0" stroke="#b8892b" strokeWidth="3" fill="none" />
      <rect x="70" y="150" width="160" height="110" rx="18" fill={f} />
      <path d="M70 186 q80 40 160 0 v-18 q0 -18 -18 -18 h-124 q-18 0 -18 18 Z" fill={d} />
      {Array.from({ length: 30 }, (_, i) => (
        <circle key={i} cx={84 + (i % 10) * 14.5} cy={206 + Math.floor(i / 10) * 16} r="3.2" fill={l} opacity=".8" />
      ))}
    </>
  ),
  boots: (f, d, l) => (
    <>
      {[0, 1].map((i) => (
        <g key={i} transform={`translate(${i * 70 - 20} ${i * 18})`}>
          <path d="M100 120 h46 v120 q46 6 66 30 v20 h-112 l-6 -14 Z" fill={i ? f : d} />
          <path d="M94 290 h118 v10 h-118 Z" fill="#2a2018" />
          <path d="M108 130 v100" stroke={l} strokeWidth="3" opacity=".3" />
        </g>
      ))}
    </>
  ),
  scarf: (f, d, l) => (
    <>
      <path d="M70 120 q80 -40 160 0 q-20 60 10 120 q-80 40 -170 10 q30 -60 0 -130 Z" fill={f} />
      <path d="M90 140 q60 -26 120 0" stroke={l} strokeWidth="4" fill="none" opacity=".5" />
      <path d="M86 200 q70 24 132 -2" stroke={d} strokeWidth="3" fill="none" opacity=".5" />
      <path d="M200 250 l30 70 -24 -6 -10 -60 Z" fill={d} />
    </>
  ),
};

export default function GarmentArt({ art, hex, colour, label, className }: Props) {
  const fill = hex;
  const dark = shade(hex, -38);
  const light = shade(hex, 70);
  const pat = pattern(colour);
  const id = `p-${art}-${hex.slice(1)}`;
  const shape = (SHAPES[art] ?? SHAPES.dress)(pat ? `url(#${id})` : fill, dark, light);
  return (
    <svg viewBox="0 0 300 400" role="img" aria-label={label} className={className} preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id={`bg-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#f7f1e5" />
          <stop offset="1" stopColor="#ebe0cc" />
        </linearGradient>
        {pat === "dots" && (
          <pattern id={id} width="18" height="18" patternUnits="userSpaceOnUse">
            <rect width="18" height="18" fill={fill} />
            <circle cx="9" cy="9" r="4" fill={light} opacity=".75" />
            <circle cx="0" cy="0" r="2" fill="#e6b13a" />
            <circle cx="18" cy="18" r="2" fill="#e6b13a" />
          </pattern>
        )}
        {pat === "zigzag" && (
          <pattern id={id} width="24" height="16" patternUnits="userSpaceOnUse">
            <rect width="24" height="16" fill={fill} />
            <path d="M0 12 L6 4 L12 12 L18 4 L24 12" stroke="#1f3b2f" strokeWidth="2.5" fill="none" />
          </pattern>
        )}
        {pat === "check" && (
          <pattern id={id} width="28" height="28" patternUnits="userSpaceOnUse">
            <rect width="28" height="28" fill={fill} />
            <rect width="14" height="28" fill="#1a1a1a" opacity=".35" />
            <rect width="28" height="14" fill="#1a1a1a" opacity=".35" />
          </pattern>
        )}
        {pat === "kente" && (
          <pattern id={id} width="30" height="30" patternUnits="userSpaceOnUse">
            <rect width="30" height="30" fill={fill} />
            <rect width="30" height="6" fill="#0f5132" />
            <rect y="12" width="10" height="18" fill="#8b1e3f" opacity=".85" />
            <rect x="20" y="12" width="10" height="18" fill="#1c2541" opacity=".85" />
          </pattern>
        )}
      </defs>
      <rect width="300" height="400" fill={`url(#bg-${id})`} />
      <path d="M40 400 V150 a110 110 0 0 1 220 0 V400 Z" fill="#fffaf0" opacity=".7" />
      <ellipse cx="150" cy="372" rx="96" ry="10" fill="#000" opacity=".07" />
      {shape}
    </svg>
  );
}
