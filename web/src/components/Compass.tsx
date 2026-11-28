import { useTranslation } from "react-i18next";
import type { Meta, Results } from "../api";
import { AXIS_COLORS, QUADRANT_COLORS } from "../colors";
import More from "./More";
import { score } from "../format";

const SIZE = 360;
const LABELLED = 5;  // Development strip: parties labelled besides your top matches
const DOT = 5;
const PAD = 36;
const SPAN = SIZE - 2 * PAD;

// Map a coordinate in [-1, 1] to SVG space (y grows downwards, so flip it).
const sx = (x: number) => PAD + ((x + 1) / 2) * SPAN;
const sy = (y: number) => PAD + ((1 - y) / 2) * SPAN;

interface Box { x: number; y: number; w: number; h: number }
const overlaps = (a: Box, b: Box) =>
  a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

// Place each label next to its dot without overlapping dots, earlier labels or
// the "You" marker: try above, below, right and left, then the same further
// away; fall back to above if everything is taken.
function placeLabels(points: { key: string; x: number; y: number; text: string }[], taken: Box[]) {
  const placed: Record<string, { x: number; y: number; anchor: "middle" | "start" | "end" }> = {};
  for (const p of points) {
    const w = p.text.length * 7 + 4, h = 13;
    const candidates = [1, 2.2].flatMap((d) => [
      { x: p.x, y: p.y - 10 * d, anchor: "middle" as const, box: { x: p.x - w / 2, y: p.y - 10 * d - 11, w, h } },
      { x: p.x, y: p.y + 10 * d + 9, anchor: "middle" as const, box: { x: p.x - w / 2, y: p.y + 10 * d - 2, w, h } },
      { x: p.x + 10 * d, y: p.y + 4, anchor: "start" as const, box: { x: p.x + 10 * d - 2, y: p.y - 7, w, h } },
      { x: p.x - 10 * d, y: p.y + 4, anchor: "end" as const, box: { x: p.x - 10 * d + 2 - w, y: p.y - 7, w, h } },
    ]);
    const choice = candidates.find((c) => !taken.some((t) => overlaps(t, c.box))) ?? candidates[0];
    taken.push(choice.box);
    placed[p.key] = choice;
  }
  return placed;
}

// "You": a person icon in a ringed badge, so it can't be mistaken for a party.
export function YouMarker({ cx, cy, r = 8 }: { cx: number; cy: number; r?: number }) {
  const k = r / 8;
  return (
    <g transform={`translate(${cx} ${cy})`} pointerEvents="none">
      <circle r={r + 2} fill="var(--color-accent)" />
      <circle r={r} fill="var(--color-fg)" />
      <circle cy={-2.3 * k} r={2.4 * k} fill="var(--color-card)" />
      <path d={`M${-4.6 * k},${5.2 * k} a${4.6 * k},${4.2 * k} 0 0 1 ${9.2 * k},0 z`} fill="var(--color-card)" />
    </g>
  );
}

const shortName = (abbreviation: string) => abbreviation.split("/").pop()!.split("-")[0];

// Your match with each seated party, and the top three (linked to you on the compass)
// among those you identify with at least half-way: below 50% a party leans against you.
function matches(results: Results) {
  const total = Object.fromEntries(results.parties.map((p) => [p.abbreviation, p.total]));
  const seated = results.parties.filter((p) => p.seats > 0);
  return { total, top: seated.slice(0, 3).filter((p) => p.total >= 0).map((p) => p.abbreviation) };
}

// Parties picked in the PartySelector (shared by the compass and the Development strip).
export interface Selection { selected: string[]; onToggle: (party: string) => void; onClear: () => void }

// Chips to highlight parties on the compass and the Development strip; the others are greyed out.
export function PartySelector({ results, selected, onToggle }: { results: Results } & Selection) {
  const { t } = useTranslation();
  const chip = (p: Results["compass"]["parties"][number]) => (
    <button key={p.abbreviation} className="chip chip-small" aria-pressed={selected.includes(p.abbreviation)}
      onClick={() => onToggle(p.abbreviation)}>
      <span className="dot" style={{ background: p.color ?? "#64748b" }} />{shortName(p.abbreviation)}
    </button>
  );
  return (
    <div className="party-selector" role="group" aria-label={t("compass.selector")}>
      <span className="small muted">{t("compass.selector")}</span>
      {results.compass.parties.filter((p) => p.seats).map(chip)}
      {results.compass.parties.some((p) => !p.seats) && (
        <details className="more-parties">
          <summary className="small">{t("compass.more")}</summary>
          <div className="party-selector">{results.compass.parties.filter((p) => !p.seats).map(chip)}</div>
        </details>
      )}
    </div>
  );
}

export default function Compass({ results, selected, onToggle, onClear }: { results: Results } & Selection) {
  const { t } = useTranslation();
  const { you } = results.compass;
  // Parties in parliament, plus any unseated party picked in the selector.
  const parties = results.compass.parties.filter((p) => p.seats || selected.includes(p.abbreviation));
  const match = matches(results);
  // Selected parties (dot click or the selector) show their range; the rest are greyed out.
  // Clicking an empty part of the compass clears the selection.
  const label = (abbreviation: string) =>
    shortName(abbreviation);
  const youBox = { x: sx(you.x) - 18, y: sy(you.y) - 12, w: 36, h: 40 };
  const dots = parties.map((p) => ({ x: sx(p.x) - DOT, y: sy(p.y) - DOT, w: 2 * DOT, h: 2 * DOT }));
  const labels = placeLabels(
    // Top matches first, so their longer labels get the best spots.
    [...parties].sort((a, b) =>
      Number(match.top.includes(b.abbreviation)) - Number(match.top.includes(a.abbreviation)) || b.seats - a.seats,
    ).map((p) => ({ key: p.abbreviation, x: sx(p.x), y: sy(p.y), text: label(p.abbreviation) })),
    [youBox, ...dots],
  );

  return (
    <svg onClick={(e) => { if (!(e.target as Element).closest("[data-party]")) onClear(); }} viewBox={`0 0 ${SIZE} ${SIZE}`} role="img"
      aria-label={t("compass.label", { x: you.x.toFixed(2), y: you.y.toFixed(2) })}>
      <g opacity={0.45}>
        <rect x={PAD} y={PAD} width={SPAN / 2} height={SPAN / 2} fill={QUADRANT_COLORS.authLeft} />
        <rect x={PAD + SPAN / 2} y={PAD} width={SPAN / 2} height={SPAN / 2} fill={QUADRANT_COLORS.authRight} />
        <rect x={PAD} y={PAD + SPAN / 2} width={SPAN / 2} height={SPAN / 2} fill={QUADRANT_COLORS.libLeft} />
        <rect x={PAD + SPAN / 2} y={PAD + SPAN / 2} width={SPAN / 2} height={SPAN / 2} fill={QUADRANT_COLORS.libRight} />
      </g>
      {[-0.5, 0.5].map((g) => (
        <g key={g} stroke="var(--color-border)" strokeWidth={1}>
          <line x1={sx(g)} y1={PAD} x2={sx(g)} y2={PAD + SPAN} />
          <line x1={PAD} y1={sy(g)} x2={PAD + SPAN} y2={sy(g)} />
        </g>
      ))}
      <line x1={sx(0)} y1={PAD} x2={sx(0)} y2={PAD + SPAN} stroke="var(--color-muted-fg)" strokeWidth={1.5} />
      <line x1={PAD} y1={sy(0)} x2={PAD + SPAN} y2={sy(0)} stroke="var(--color-muted-fg)" strokeWidth={1.5} />

      <g fontSize={11} fill="var(--color-muted-fg)" textAnchor="middle">
        <text x={SIZE / 2} y={PAD - 12}>{t("compass.top")}</text>
        <text x={SIZE / 2} y={SIZE - PAD + 22}>{t("compass.bottom")}</text>
        <text x={PAD - 8} y={SIZE / 2} transform={`rotate(-90 ${PAD - 8} ${SIZE / 2})`}>{t("compass.left")}</text>
        <text x={SIZE - PAD + 14} y={SIZE / 2} transform={`rotate(90 ${SIZE - PAD + 14} ${SIZE / 2})`}>{t("compass.right")}</text>
      </g>

      {/* Ranges first, so dots and labels stay on top. */}
      {parties.map((p) => {
        const isFocused = selected.includes(p.abbreviation);
        const faded = selected.length > 0 && !isFocused;
        return (
          <polygon key={`range-${p.abbreviation}`} pointerEvents="none"
            points={p.range.map(([x, y]) => `${sx(x)},${sy(y)}`).join(" ")}
            fill="#334155" fillOpacity={isFocused ? 0.18 : faded ? 0.02 : 0.05}
            stroke={isFocused ? "#0f172a" : "#334155"} strokeOpacity={isFocused ? 0.9 : faded ? 0.15 : 0.45}
            strokeWidth={isFocused ? 2 : 1} strokeDasharray={isFocused ? undefined : "4 3"} />
        );
      })}

      {/* Lines from you to your three best matches. */}
      {match.top.map((abbreviation, i) => {
        const p = parties.find((q) => q.abbreviation === abbreviation)!;
        return (
          <line key={`link-${abbreviation}`} x1={sx(you.x)} y1={sy(you.y)} x2={sx(p.x)} y2={sy(p.y)}
            stroke="var(--color-accent)" strokeWidth={[2.5, 1.75, 1.25][i]} strokeOpacity={selected.length ? 0.25 : 0.85}
            strokeLinecap="round" />
        );
      })}

      {parties.map((p) => {
        const faded = selected.length > 0 && !selected.includes(p.abbreviation);
        // Only the dot toggles the party's range; a second click hides it again.
        const toggle = () => onToggle(p.abbreviation);
        return (
          <g key={p.abbreviation} opacity={faded ? 0.25 : 1}>
            <g data-party={p.abbreviation} style={{ cursor: "pointer" }} onClick={toggle} tabIndex={0} role="button"
              aria-pressed={selected.includes(p.abbreviation)}
              aria-label={t("compass.party", { party: p.abbreviation, pct: score(match.total[p.abbreviation]) })}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } }}>
              {/* Invisible, slightly larger hit area so the small dot is easy to click. */}
              <circle cx={sx(p.x)} cy={sy(p.y)} r={DOT + 4} fill="transparent" />
              <circle cx={sx(p.x)} cy={sy(p.y)} r={DOT} stroke="#ffffff" strokeWidth={1.5}
                fill={p.color ?? "#64748b"} />
              <circle cx={sx(p.x)} cy={sy(p.y)} r={DOT} fill="none" stroke="#334155" strokeWidth={1} />
            </g>
            <text pointerEvents="none" x={labels[p.abbreviation].x} y={labels[p.abbreviation].y} fontSize={11}
              textAnchor={labels[p.abbreviation].anchor} fill="var(--color-fg)" fontWeight={700}
              paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>
              {label(p.abbreviation)}
            </text>
          </g>
        );
      })}

      <YouMarker cx={sx(you.x)} cy={sy(you.y)} />
      <text x={sx(you.x)} y={sy(you.y) + 22} fontSize={12} fontWeight={700} textAnchor="middle" fill="var(--color-fg)"
        paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{t("compass.you")}</text>
    </svg>
  );
}

// Development (Sustainability vs Growth) cuts across left and right, so it gets
// its own scale under the compass, with you and the parties on it.
export function DevelopmentStrip({ meta, results, selected }: { meta: Meta; results: Results; selected: string[] }) {
  const { t } = useTranslation();
  const axis = meta.axes.find((a) => a.key === "development")!;
  const [neg, pos] = AXIS_COLORS.development;
  const { you } = results.compass;
  // Parties in parliament, plus any unseated party picked in the selector.
  const parties = results.compass.parties.filter((p) => p.seats || selected.includes(p.abbreviation));
  const match = matches(results);
  const WIDTH = SIZE, LINE = 50, x = (v: number) => PAD + ((v + 1) / 2) * SPAN;

  // Labels alternate between rows above and below the line, first row with room.
  const rows: number[][] = [[], [], [], []]; // right edges of the labels already in each row
  const ROW_Y = [LINE - 14, LINE + 25, LINE - 30, LINE + 40];
  // With many parties, only the largest ones and your best matches get a label
  // (the rest show it on hover), and a label that doesn't fit in any row is dropped.
  const labelled = new Set(selected.length ? selected
    : [...[...parties].sort((a, b) => b.seats - a.seats).slice(0, LABELLED).map((p) => p.abbreviation), ...match.top]);
  const placed = [...parties].sort((a, b) => a.development - b.development).map((p) => {
    const text = shortName(p.abbreviation), w = text.length * 8 + 8, left = x(p.development) - w / 2;
    const row = labelled.has(p.abbreviation) ? rows.findIndex((r) => r.every((right) => right < left)) : -1;
    if (row >= 0) rows[row].push(left + w);
    return { p, text, y: row >= 0 ? ROW_Y[row] : null };
  });

  return (
    <figure className="dev-strip">
      <svg viewBox={`0 0 ${WIDTH} 112`} role="img"
        aria-label={t("compass.developmentLabel", { axis: axis.name, value: you.development.toFixed(2),
          negative: axis.negative, positive: axis.positive })}>
        <defs>
          <linearGradient id="dev-gradient">
            <stop offset="0%" stopColor={neg} /><stop offset="100%" stopColor={pos} />
          </linearGradient>
        </defs>
        <rect x={PAD} y={LINE - 5} width={SPAN} height={10} rx={5} fill="url(#dev-gradient)" opacity={0.75} />
        <line x1={x(0)} y1={LINE - 7} x2={x(0)} y2={LINE + 7} stroke="var(--color-muted-fg)" />
        {placed.map(({ p, text, y }) => (
          <g key={p.abbreviation} opacity={selected.length && !selected.includes(p.abbreviation) ? 0.2 : 1}>
            <circle cx={x(p.development)} cy={LINE} r={6.5} stroke="#ffffff" strokeWidth={1.75}
              fill={p.color ?? "#64748b"}><title>{`${p.abbreviation}: ${p.development.toFixed(2)}`}</title></circle>
            {y !== null && (
              <text x={x(p.development)} y={y} fontSize={12} textAnchor="middle" fill="var(--color-fg)"
                fontWeight={match.top.includes(p.abbreviation) ? 700 : 400}
                paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{text}</text>
            )}
          </g>
        ))}
        <YouMarker cx={x(you.development)} cy={LINE} r={8} />
        <g fontSize={10} fill="var(--color-muted-fg)">
          <text x={PAD - 4} y={LINE + 4} textAnchor="end">−1</text>
          <text x={PAD + SPAN + 4} y={LINE + 4}>+1</text>
          <text x={PAD} y={108}>{axis.negative}</text>
          <text x={PAD + SPAN} y={108} textAnchor="end">{axis.positive}</text>
        </g>
      </svg>
      <figcaption className="small"><strong>{axis.name}</strong>{" "}
        <span className="muted">{t("compass.developmentShort")}</span>
        <More inline>{t("compass.development")}</More></figcaption>
    </figure>
  );
}
