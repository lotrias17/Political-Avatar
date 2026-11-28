import { useEffect, useMemo, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { clickExpands } from "./Expandable";
import { useTranslation } from "react-i18next";
import type { Meta, Results } from "../api";
import { AXIS_COLORS, QUADRANT_COLORS } from "../colors";
import { YouMarker } from "./Compass";
import AxisSelect from "./AxisSelect";
import More from "./More";

// Four ways to compare you with the parties without merging sliders into one
// scale. All of them use the party selector; with nothing selected they show
// your closest parties (or, in the strips and the heatmap, every seated party).

type View = "strips" | "spider" | "axes" | "heatmap";
type Level = "broad" | "sliders";

interface Dimension { key: string; name: string; negative: string; positive: string; axis: string }
interface Point { abbreviation: string; color: string; values: Record<string, number>; half: Record<string, number>; seats: number }

const short = (abbreviation: string) => abbreviation.split("/").pop()!.split("-")[0];
const fmt = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}`;

function dimensions(meta: Meta, level: Level): Dimension[] {
  return level === "broad"
    ? meta.axes.map((a) => ({ key: a.key, name: a.name, negative: a.negative, positive: a.positive, axis: a.key }))
    : meta.axes.flatMap((a) => a.subAxes.map((s) => ({ key: s.key, name: s.name, negative: s.negative, positive: s.positive, axis: a.key })));
}

interface Props { meta: Meta; results: Results; selected: string[]; onToggle: (party: string) => void; children?: ReactNode }

export default function Comparison({ meta, results, selected, onToggle, children }: Props) {
  const { t } = useTranslation();
  const [view, setView] = useState<View>("axes");
  const [level, setLevel] = useState<Level>("broad");
  const dims = dimensions(meta, level);
  const allDims = [...dimensions(meta, "broad"), ...dimensions(meta, "sliders")];
  const [xKey, setXKey] = useState("economic");
  const [yKey, setYKey] = useState("civil");

  const you: Record<string, number> = {};
  results.axes.forEach((a) => { you[a.key] = a.score; a.subAxes.forEach((s) => { you[s.key] = s.score; }); });
  // A broad axis's spread is its sliders' mean.
  const withBroad = (values: Record<string, number>) => ({
    ...Object.fromEntries(meta.axes.map((a) => [a.key, a.subAxes.reduce((s, x) => s + values[x.key], 0) / a.subAxes.length])),
    ...values,
  });
  const parties: Point[] = results.compass.parties.filter((p) => p.seats || selected.includes(p.abbreviation)).map((p) => ({
    abbreviation: p.abbreviation, color: p.color ?? "#64748b", values: { ...p.broad, ...p.scores }, half: withBroad(p.half),
    seats: p.seats,
  }));
  // Parties in order of how much you identify with them.
  const order = Object.fromEntries(results.parties.map((p, i) => [p.abbreviation, i]));
  parties.sort((a, b) => order[a.abbreviation] - order[b.abbreviation]);
  const closest = parties.slice(0, 3).map((p) => p.abbreviation);
  const shown = selected.length ? selected : closest;
  const highlighted = (p: Point) => !selected.length || selected.includes(p.abbreviation);
  // Your best matches among seated parties (above 0), joined to you on the map.
  const matches = results.parties.filter((p) => p.seats > 0).slice(0, 3).filter((p) => p.total >= 0)
    .map((p) => ({ abbreviation: p.abbreviation, score: p.total }));

  const views: View[] = ["axes", "strips", "spider", "heatmap"];
  // Party cloud style on the two-axes view, remembered per browser.
  const [cloudStyle, setCloudStyleState] = useState<CloudStyle>(() => {
    try {
      const saved = localStorage.getItem("political-avatar.clouds");
      return (CLOUD_STYLES as readonly string[]).includes(saved ?? "") ? saved as CloudStyle : "solid";
    } catch { return "solid"; }
  });
  const setCloudStyle = (style: CloudStyle) => {
    setCloudStyleState(style);
    try { localStorage.setItem("political-avatar.clouds", style); } catch { /* storage unavailable */ }
  };
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    if (!expanded) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setExpanded(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [expanded]);
  const card = (
    <section className={`card position-card${expanded ? " expanded" : " expandable"}`} aria-labelledby="compare-heading"
      title={expanded ? undefined : t("compare.clickToExpand")}
      onClick={(e) => { e.stopPropagation(); if (!expanded && clickExpands(e)) setExpanded(true); }}>
      <div className="card-header">
        <h2 id="compare-heading">{t("compare.yourPosition")}</h2>
        <button className="btn btn-small expand-btn" onClick={() => setExpanded(!expanded)} aria-expanded={expanded}>
          {expanded ? t("compare.collapse") : t("compare.expand")}
        </button>
      </div>
      <div className="position-layout">
        <div className="position-viz">
          {view === "axes" && <TwoAxes x={allDims.find((d) => d.key === xKey)!} y={allDims.find((d) => d.key === yKey)!}
            you={you} parties={parties} highlighted={highlighted} selected={selected} onToggle={onToggle} matches={matches}
            cloudStyle={cloudStyle} />}
          {view === "strips" && <Strips dims={dims} you={you} parties={parties} highlighted={highlighted} labelled={shown}
            axisName={(k) => meta.axes.find((a) => a.key === k)!.name} grouped={level === "sliders"} />}
          {view === "spider" && <Spider dims={dims} you={you} parties={parties.filter((p) => shown.includes(p.abbreviation))}
            axisName={(k) => meta.axes.find((a) => a.key === k)!.name} />}
          {view === "heatmap" && <Heatmap dims={dims} you={you} parties={parties.filter(highlighted)} />}
        </div>
        <aside className="position-side">
          <div className="segmented view-switch" role="group" aria-label={t("compare.title")}>
            {views.map((v) => <button key={v} aria-pressed={view === v} onClick={() => setView(v)}>{t(`compare.views.${v}`)}</button>)}
          </div>
          {view === "axes" ? (
            <div className="axis-pickers stacked">
              <AxisSelect meta={meta} value={xKey} onChange={setXKey} label={t("compare.xAxis")} />
              <AxisSelect meta={meta} value={yKey} onChange={setYKey} label={t("compare.yAxis")} />
              <div className="cloud-picker">
                <span>{t("compare.clouds.title")}</span>
                <div className="segmented" role="group" aria-label={t("compare.clouds.title")}>
                  {CLOUD_STYLES.map((style) => (
                    <button key={style} aria-pressed={cloudStyle === style} onClick={() => setCloudStyle(style)}>
                      {t(`compare.clouds.${style}`)}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="segmented" role="group" aria-label={t("compare.level")}>
              {(["broad", "sliders"] as Level[]).map((l) => (
                <button key={l} aria-pressed={level === l} onClick={() => setLevel(l)}>{t(`compare.levels.${l}`)}</button>
              ))}
            </div>
          )}
          {children}
          <More>{t(`compare.help.${view}`)}</More>
        </aside>
      </div>
    </section>
  );
  return expanded ? createPortal(<div className="modal-backdrop" onClick={() => setExpanded(false)}>{card}</div>, document.body) : card;
}

// One scale per axis or slider, with you and the parties on it; in the slider
// view, sliders are grouped under their broad axis.
function Strips({ dims, you, parties, highlighted, labelled, axisName, grouped }: {
  dims: Dimension[]; you: Record<string, number>; parties: Point[]; highlighted: (p: Point) => boolean;
  labelled: string[]; axisName: (key: string) => string; grouped: boolean;
}) {
  const W = 900, L = 190, R = 24, SPAN = W - L - R, ROW = 70, HEADER = 34;
  const x = (v: number) => L + ((v + 1) / 2) * SPAN;
  // Vertical layout: an optional category header before each broad axis's sliders.
  let cursor = 8;
  const rows = dims.map((d, i) => {
    const header = grouped && (i === 0 || dims[i - 1].axis !== d.axis);
    if (header) cursor += HEADER;
    const y = cursor + 34;
    cursor += ROW;
    return { d, y, header };
  });
  return (
    <svg viewBox={`0 0 ${W} ${cursor + 6}`} className="compare-svg" role="img"
      aria-label={dims.map((d) => `${d.name}: ${fmt(you[d.key])}`).join(", ")}>
      <defs>
        {dims.map((d) => {
          const [neg, pos] = AXIS_COLORS[d.axis];
          return (
            <linearGradient key={d.key} id={`strip-${d.key}`}>
              <stop offset="0%" stopColor={neg} /><stop offset="100%" stopColor={pos} />
            </linearGradient>
          );
        })}
        <filter id="ball-shadow" x="-50%" y="-50%" width="200%" height="200%">
          <feDropShadow dx="0" dy="1" stdDeviation="1.2" floodOpacity="0.35" />
        </filter>
      </defs>
      {rows.map(({ d, y, header }) => {
        const [neg, pos] = AXIS_COLORS[d.axis];
        let lastLabel = -Infinity;
        return (
          <g key={d.key}>
            {header && (
              <text x={0} y={y - 52} fontSize={13} fontWeight={800} letterSpacing="0.08em" fill={neg}>
                {axisName(d.axis).toUpperCase()}
              </text>
            )}
            <text x={0} y={y + 5} fontSize={16} fontWeight={700} fill="var(--color-fg)">{d.name}</text>
            <text x={L} y={y - 16} fontSize={12} fontWeight={600} fill={neg}>{d.negative}</text>
            <text x={L + SPAN} y={y - 16} fontSize={12} fontWeight={600} textAnchor="end" fill={pos}>{d.positive}</text>
            <rect x={L} y={y - 6} width={SPAN} height={12} rx={6} fill={`url(#strip-${d.key})`} opacity={0.5} />
            <line x1={x(0)} y1={y - 10} x2={x(0)} y2={y + 10} stroke="var(--color-muted-fg)" strokeWidth={1.5} />
            {[...parties].sort((a, b) => a.values[d.key] - b.values[d.key]).map((p) => {
              const px = x(p.values[d.key]);
              const label = labelled.includes(p.abbreviation) && px - lastLabel > 42;
              if (label) lastLabel = px;
              return (
                <g key={p.abbreviation} opacity={highlighted(p) ? 1 : 0.15}>
                  <circle cx={px} cy={y} r={8} fill={p.color} stroke="#fff" strokeWidth={1} filter="url(#ball-shadow)">
                    <title>{`${p.abbreviation}: ${fmt(p.values[d.key])}`}</title>
                  </circle>
                  {label && <text x={px} y={y + 26} fontSize={13} fontWeight={700} textAnchor="middle" fill="var(--color-fg)"
                    paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{short(p.abbreviation)}</text>}
                </g>
              );
            })}
            <YouMarker cx={x(you[d.key])} cy={y} r={10} />
          </g>
        );
      })}
    </svg>
  );
}

// A radar with one spoke per axis, turned towards the pole you lean to: the
// edge is fully your pole, the centre fully the opposite one, the solid ring
// neutral. Parties use the same orientation, so shapes compare directly. Each
// spoke names the axis, your pole (coloured) and the opposite one (greyed).
function Spider({ dims, you, parties, axisName }: {
  dims: Dimension[]; you: Record<string, number>; parties: Point[]; axisName: (key: string) => string;
}) {
  const { t } = useTranslation();
  // Wider than tall so the side labels fit; the chart fills most of it.
  const many = dims.length > 10, W = 760, H = many ? 690 : 650, CX = W / 2, CY = (many ? 650 : H) / 2 + 8, R = 225;
  const towardsPositive = Object.fromEntries(dims.map((d) => [d.key, you[d.key] >= 0]));
  const angle = (i: number) => -Math.PI / 2 + (i / dims.length) * 2 * Math.PI;
  const at = (i: number, r: number) => [CX + r * Math.cos(angle(i)), CY + r * Math.sin(angle(i))];
  const atAngle = (a: number, r: number) => [CX + r * Math.cos(a), CY + r * Math.sin(a)].map((n) => n.toFixed(1)).join(",");
  // With the 21 sliders, a tinted wedge ("aura") behind each broad axis's spokes, in the colour of the
  // pole you lean to on that axis, with the axis name outside the rim.
  const step = (2 * Math.PI) / dims.length;
  const groups = many ? dims.reduce<{ axis: string; first: number; last: number }[]>((acc, d, i) => {
    const g = acc[acc.length - 1];
    if (g && g.axis === d.axis) g.last = i; else acc.push({ axis: d.axis, first: i, last: i });
    return acc;
  }, []) : [];
  const radius = (d: Dimension, v: number) => (((towardsPositive[d.key] ? v : -v) + 1) / 2) * R;
  const path = (values: Record<string, number>) =>
    dims.map((d, i) => `${i ? "L" : "M"}${at(i, radius(d, values[d.key])).map((n) => n.toFixed(1)).join(",")}`).join(" ") + "Z";
  return (
    <div className="spider">
      <svg viewBox={`0 0 ${W} ${H}`} className="compare-svg" role="img" aria-label={t("compare.views.spider")}>
        {groups.map((g) => {
          const members = dims.slice(g.first, g.last + 1);
          const lean = members.reduce((s, d) => s + you[d.key], 0) / members.length;
          const colour = AXIS_COLORS[g.axis][lean >= 0 ? 1 : 0];
          const a0 = angle(g.first) - step / 2 + 0.015, a1 = angle(g.last) + step / 2 - 0.015;
          const large = a1 - a0 > Math.PI ? 1 : 0;
          const rOut = R + 18, rBand = R + 12;
          const mid = (a0 + a1) / 2;
          const [tx, ty] = atAngle(mid, R + 100).split(",").map(Number);
          return (
            <g key={g.axis}>
              <path d={`M${CX},${CY} L${atAngle(a0, rOut)} A${rOut},${rOut} 0 ${large} 1 ${atAngle(a1, rOut)} Z`}
                fill={colour} fillOpacity={0.09} />
              <path d={`M${atAngle(a0, rBand)} A${rBand},${rBand} 0 ${large} 1 ${atAngle(a1, rBand)}`}
                fill="none" stroke={colour} strokeOpacity={0.55} strokeWidth={6} strokeLinecap="round" />
              <text x={tx} y={ty} textAnchor="middle" dominantBaseline="middle" fontSize={15} fontWeight={800}
                fill={colour} paintOrder="stroke" stroke="var(--color-card)" strokeWidth={4}>{axisName(g.axis)}</text>
            </g>
          );
        })}
        {[0.25, 0.5, 0.75, 1].map((f) => (
          <circle key={f} cx={CX} cy={CY} r={R * f} fill="none" stroke="var(--color-border)"
            strokeWidth={f === 0.5 ? 2 : 1} strokeDasharray={f === 0.5 || f === 1 ? undefined : "3 5"} />
        ))}
        {dims.map((d, i) => {
          const [ex, ey] = at(i, R);
          const colour = AXIS_COLORS[d.axis][towardsPositive[d.key] ? 1 : 0];
          return <line key={d.key} x1={CX} y1={CY} x2={ex} y2={ey} stroke={colour} strokeOpacity={0.5} strokeWidth={2} />;
        })}
        {parties.map((p) => (
          <path key={p.abbreviation} d={path(p.values)} fill={p.color} fillOpacity={0.07} stroke={p.color} strokeWidth={2.5}
            strokeLinejoin="round" />
        ))}
        <path d={path(you)} fill="none" stroke="var(--color-card)" strokeWidth={8} strokeLinejoin="round" />
        <path d={path(you)} fill="var(--color-fg)" fillOpacity={0.06} stroke="var(--color-fg)" strokeWidth={3.5} strokeLinejoin="round" />
        {dims.map((d, i) => {
          const [px, py] = at(i, radius(d, you[d.key]));
          return <circle key={d.key} cx={px} cy={py} r={4.5} fill="var(--color-fg)" stroke="var(--color-card)" strokeWidth={2} />;
        })}
        {dims.map((d, i) => {
          const positive = towardsPositive[d.key];
          const [lx, ly] = at(i, R + (many ? 34 : 52));
          const mine = positive ? d.positive : d.negative, other = positive ? d.negative : d.positive;
          const size = many ? 11 : 16;
          return (
            <g key={d.key} transform={`translate(${lx} ${ly})`} textAnchor="middle">
              <title>{`${d.name}: ${d.negative} ↔ ${d.positive}`}</title>
              <text y={-size * 0.9} fontSize={size} fontWeight={800} fill="var(--color-fg)"
                paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{d.name}</text>
              <text y={size * 0.35} fontSize={size * 0.9} fontWeight={700} fill={AXIS_COLORS[d.axis][positive ? 1 : 0]}
                paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>▲ {mine}</text>
              <text y={size * 1.45} fontSize={size * 0.8} fill="var(--color-muted-fg)" opacity={0.6}
                paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>▼ {other}</text>
            </g>
          );
        })}
      </svg>
      <p className="small spider-legend">
        <span className="legend-item"><span className="legend-line" style={{ background: "var(--color-fg)" }} />{t("compass.you")}</span>
        {parties.map((p) => (
          <span key={p.abbreviation} className="legend-item">
            <span className="legend-line" style={{ background: p.color }} />{p.abbreviation}
          </span>
        ))}
      </p>
    </div>
  );
}

const CLOUD_STYLES = ["off", "solid", "soft"] as const;
type CloudStyle = typeof CLOUD_STYLES[number];

// Seeded random numbers (mulberry32), so a party's cloud keeps its shape.
function rng(seed: string) {
  let a = [...seed].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619), 2166136261) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Where a party's members sit on two axes, as sample points. Members form
// three factions: a core around the party's position, a moderate wing pulled
// towards the country's centre (the seat-weighted average), and a smaller
// radical wing pushed away from it, each slightly off to one side at random.
// So clouds are lopsided, like real parties, and big parties (wider spread)
// reach into the centre. Spread per axis comes from the party's half-range.
function partyCloud(p: Point, x: Dimension, y: Dimension, centre: [number, number], n = 200): [number, number][] {
  const random = rng(`${p.abbreviation}|${x.key}|${y.key}`);
  const gauss = () => Math.sqrt(-2 * Math.log(random() + 1e-9)) * Math.cos(2 * Math.PI * random());
  const px = p.values[x.key], py = p.values[y.key];
  const hx = Math.max(p.half[x.key] ?? 0.1, 0.03), hy = Math.max(p.half[y.key] ?? 0.1, 0.03);
  // Direction to the centre, in units of the party's own spread.
  let dx = (centre[0] - px) / hx, dy = (centre[1] - py) / hy;
  const dist = Math.hypot(dx, dy);
  if (dist < 0.2) { const a = random() * 2 * Math.PI; dx = Math.cos(a); dy = Math.sin(a); } else { dx /= dist; dy /= dist; }
  const pull = Math.min(dist * 0.6, 1.3);
  const side = () => (random() - 0.5) * 0.8;  // sideways offset of a wing
  const factions = [
    { share: 0.55, cx: 0, cy: 0, sd: 0.42 },
    { share: 0.3, cx: dx * pull - dy * side(), cy: dy * pull + dx * side(), sd: 0.38 },
    { share: 0.15, cx: -dx * 0.9 - dy * side(), cy: -dy * 0.9 + dx * side(), sd: 0.3 },
  ];
  const sameAxis = x.axis === y.axis;  // sliders of one broad axis move together
  const points: [number, number][] = [];
  for (const f of factions) {
    for (let i = 0; i < Math.round(n * f.share); i++) {
      const ox = f.cx + gauss() * f.sd;
      const oy = sameAxis ? ox * 0.85 + gauss() * f.sd * 0.4 : f.cy + gauss() * f.sd;
      // Members can't sit beyond a pole: keep them inside the chart.
      points.push([Math.max(-0.98, Math.min(0.98, px + ox * hx)), Math.max(-0.98, Math.min(0.98, py + oy * hy))]);
    }
  }
  return points;
}

// Smooth density of a party's members on a GRID x GRID lattice over [-1, 1]²
// (row 0 = top, i.e. +1 on the vertical axis), scaled so the peak is 1.
const GRID = 100;
function density(points: [number, number][], bx: number, by: number): Float32Array {
  const d = new Float32Array((GRID + 1) * (GRID + 1));
  const step = 2 / GRID;
  for (const [px, py] of points) {
    const c0 = Math.max(0, Math.floor((px - 3 * bx + 1) / step)), c1 = Math.min(GRID, Math.ceil((px + 3 * bx + 1) / step));
    const r0 = Math.max(0, Math.floor((1 - py - 3 * by) / step)), r1 = Math.min(GRID, Math.ceil((1 - py + 3 * by) / step));
    for (let r = r0; r <= r1; r++) {
      const gy = (1 - r * step - py) / by;
      for (let c = c0; c <= c1; c++) {
        const gx = (c * step - 1 - px) / bx;
        d[r * (GRID + 1) + c] += Math.exp(-0.5 * (gx * gx + gy * gy));
      }
    }
  }
  const max = d.reduce((m, v) => Math.max(m, v), 0) || 1;
  return d.map((v) => v / max);
}

// The density as a soft-edged image in the party's colour (transparent outside).
function densityImage(d: Float32Array, color: string, alpha: number, hard = false): string {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = GRID + 1;
  const ctx = canvas.getContext("2d");
  if (!ctx) return "";
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
  const img = ctx.createImageData(GRID + 1, GRID + 1);
  d.forEach((v, i) => {
    // Soft: fades in from the edge. Hard: flat colour inside the outline (a thin ramp avoids jagged pixels).
    const t = hard ? Math.min(1, Math.max(0, (v - 0.12) / 0.04)) : Math.min(1, Math.max(0, (v - 0.1) / 0.35));
    img.data.set([r, g, b, Math.round(255 * alpha * t * t * (3 - 2 * t))], i * 4);
  });
  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL();
}

// Outline of the density at `level` (marching squares), as SVG path segments in grid units.
function outline(d: Float32Array, level: number): string {
  const at = (r: number, c: number) => d[r * (GRID + 1) + c];
  const parts: string[] = [];
  const lerp = (a: number, b: number) => (level - a) / (b - a);
  for (let r = 0; r < GRID; r++) {
    for (let c = 0; c < GRID; c++) {
      const tl = at(r, c), tr = at(r, c + 1), br = at(r + 1, c + 1), bl = at(r + 1, c);
      const edges: [number, number][] = [];
      if ((tl >= level) !== (tr >= level)) edges.push([c + lerp(tl, tr), r]);
      if ((tr >= level) !== (br >= level)) edges.push([c + 1, r + lerp(tr, br)]);
      if ((bl >= level) !== (br >= level)) edges.push([c + lerp(bl, br), r + 1]);
      if ((tl >= level) !== (bl >= level)) edges.push([c, r + lerp(tl, bl)]);
      for (let k = 0; k + 1 < edges.length; k += 2) {
        parts.push(`M${edges[k][0].toFixed(2)},${edges[k][1].toFixed(2)}L${edges[k + 1][0].toFixed(2)},${edges[k + 1][1].toFixed(2)}`);
      }
    }
  }
  return parts.join("");
}

// A compass on any two axes: classic quadrant colours, each party's spread as a
// soft cloud, lines from you to your best matches, click a party to highlight it.
// Clouds show for highlighted parties (all parties when none is highlighted)
// and for the party under the pointer.
function TwoAxes({ x, y, you, parties, highlighted, selected, onToggle, matches, cloudStyle }: {
  x: Dimension; y: Dimension; you: Record<string, number>; parties: Point[]; highlighted: (p: Point) => boolean;
  selected: string[]; onToggle: (party: string) => void; matches: { abbreviation: string; score: number }[];
  cloudStyle: CloudStyle;
}) {
  const S = 460, P = 46, SPAN = S - 2 * P;
  const sx = (v: number) => P + ((Math.max(-1, Math.min(1, v)) + 1) / 2) * SPAN;
  const sy = (v: number) => P + ((1 - Math.max(-1, Math.min(1, v))) / 2) * SPAN;
  const [xn, xp] = AXIS_COLORS[x.axis];
  const [yn, yp] = AXIS_COLORS[y.axis];
  const H = SPAN / 2;
  const [hovered, setHovered] = useState<string | null>(null);
  const seated = parties.filter((p) => p.seats > 0);
  const seats = seated.reduce((s, p) => s + p.seats, 0) || 1;
  const centre: [number, number] = [seated.reduce((s, p) => s + p.seats * p.values[x.key], 0) / seats,
                                    seated.reduce((s, p) => s + p.seats * p.values[y.key], 0) / seats];
  // Clouds: highlighted parties, or all when none is highlighted; plus the party under the pointer.
  const shownClouds = cloudStyle === "off" ? [] :
    parties.filter((p) => p.abbreviation === hovered || (selected.length ? selected.includes(p.abbreviation) : true));
  // Density per party for these two axes (recomputed only when the axes or parties change).
  const clouds = useMemo(() => Object.fromEntries(parties.map((p) => {
    const hx = Math.max(p.half[x.key] ?? 0.1, 0.03), hy = Math.max(p.half[y.key] ?? 0.1, 0.03);
    const points = partyCloud(p, x, y, centre);
    return [p.abbreviation, { points, d: density(points, hx * 0.32, hy * 0.32) }];
  })), [parties.map((p) => p.abbreviation).join(), x.key, y.key]);  // eslint-disable-line react-hooks/exhaustive-deps
  const images = useMemo(() => Object.fromEntries(parties.map((p) => {
    const { d } = clouds[p.abbreviation];
    // Both styles are kept ready so switching between them can cross-fade.
    return [p.abbreviation, {
      solid: densityImage(d, p.color, 0.3, true), solidStrong: densityImage(d, p.color, 0.54, true),
      soft: densityImage(d, p.color, 0.32), softStrong: densityImage(d, p.color, 0.58),
      edge: outline(d, 0.14),
    }];
  })), [clouds]);  // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <svg viewBox={`0 0 ${S} ${S}`} className="compare-svg square" role="img" aria-label={`${x.name} / ${y.name}`}>
      <defs>
        <clipPath id="plot-area"><rect x={P} y={P} width={SPAN} height={SPAN} /></clipPath>
        <linearGradient id="two-x"><stop offset="0%" stopColor={xn} /><stop offset="100%" stopColor={xp} /></linearGradient>
        <linearGradient id="two-y" x1="0" y1="1" x2="0" y2="0"><stop offset="0%" stopColor={yn} /><stop offset="100%" stopColor={yp} /></linearGradient>
      </defs>
      <g opacity={0.42}>
        <rect x={P} y={P} width={H} height={H} fill={QUADRANT_COLORS.authLeft} />
        <rect x={P + H} y={P} width={H} height={H} fill={QUADRANT_COLORS.authRight} />
        <rect x={P} y={P + H} width={H} height={H} fill={QUADRANT_COLORS.libLeft} />
        <rect x={P + H} y={P + H} width={H} height={H} fill={QUADRANT_COLORS.libRight} />
      </g>
      <rect x={P} y={P + SPAN + 4} width={SPAN} height={6} rx={3} fill="url(#two-x)" opacity={0.8} />
      <rect x={P - 10} y={P} width={6} height={SPAN} rx={3} fill="url(#two-y)" opacity={0.8} />
      <line x1={sx(0)} y1={P} x2={sx(0)} y2={P + SPAN} stroke="var(--color-muted-fg)" strokeWidth={1.5} />
      <line x1={P} y1={sy(0)} x2={P + SPAN} y2={sy(0)} stroke="var(--color-muted-fg)" strokeWidth={1.5} />
      <g fontSize={12} fontWeight={600}>
        <text x={P} y={P + SPAN + 24} fill={xn}>{x.negative}</text>
        <text x={P + SPAN} y={P + SPAN + 24} textAnchor="end" fill={xp}>{x.positive}</text>
        <text x={S / 2} y={P + SPAN + 40} textAnchor="middle" fontWeight={800} fontSize={14} fill="var(--color-fg)">{x.name}</text>
        <text x={P + 6} y={P + SPAN - 8} fill={yn} paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{y.negative}</text>
        <text x={P + 6} y={P + 16} fill={yp} paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{y.positive}</text>
        <text x={14} y={S / 2} textAnchor="middle" fontWeight={800} fontSize={14} fill="var(--color-fg)"
          transform={`rotate(-90 14 ${S / 2})`}>{y.name}</text>
      </g>
      <g className="cloud-layer" clipPath="url(#plot-area)" pointerEvents="none">
        {/* Every cloud stays drawn; style, visibility and emphasis fade via opacity (see .cloud-fade). */}
        {parties.map((p) => {
          const shown = shownClouds.includes(p);
          const strong = p.abbreviation === hovered || selected.includes(p.abbreviation);
          const img = images[p.abbreviation];
          const grid = `translate(${P} ${P}) scale(${SPAN / GRID})`;
          const box = { x: P - SPAN / GRID / 2, y: P - SPAN / GRID / 2, width: SPAN * (GRID + 1) / GRID, height: SPAN * (GRID + 1) / GRID };
          const solid = cloudStyle === "solid";
          // Grid cell (c, r) sits at chart position (P + c * SPAN / GRID, P + r * SPAN / GRID).
          return (
            <g key={`cloud-${p.abbreviation}`} className="cloud-fade" style={{ opacity: shown ? 1 : 0 }}>
              <image className="cloud-fade" href={img.solid} {...box} preserveAspectRatio="none" style={{ opacity: solid && !strong ? 1 : 0 }} />
              <image className="cloud-fade" href={img.solidStrong} {...box} preserveAspectRatio="none" style={{ opacity: solid && strong ? 1 : 0 }} />
              <image className="cloud-fade" href={img.soft} {...box} preserveAspectRatio="none" style={{ opacity: !solid && !strong ? 1 : 0 }} />
              <image className="cloud-fade" href={img.softStrong} {...box} preserveAspectRatio="none" style={{ opacity: !solid && strong ? 1 : 0 }} />
              <path className="cloud-fade" d={img.edge} transform={grid} fill="none" stroke={p.color} style={{ opacity: solid ? 1 : 0 }}
                strokeOpacity={strong ? 0.95 : 0.7} strokeWidth={(strong ? 2.2 : 1.5) * GRID / SPAN} strokeLinecap="round" />
            </g>
          );
        })}
      </g>
      {matches.map((m, i) => {
        const p = parties.find((q) => q.abbreviation === m.abbreviation);
        if (!p) return null;
        return <line key={`link-${m.abbreviation}`} x1={sx(you[x.key])} y1={sy(you[y.key])} x2={sx(p.values[x.key])}
          y2={sy(p.values[y.key])} stroke="var(--color-accent)" strokeWidth={[2.5, 1.75, 1.25][i]}
          strokeOpacity={selected.length ? 0.25 : 0.85} strokeLinecap="round" />;
      })}
      {parties.map((p) => (
        <g key={p.abbreviation} opacity={highlighted(p) ? 1 : 0.2} style={{ cursor: "pointer" }} role="button" tabIndex={0}
          onMouseEnter={() => setHovered(p.abbreviation)} onMouseLeave={() => setHovered(null)}
          onFocus={() => setHovered(p.abbreviation)} onBlur={() => setHovered(null)}
          aria-pressed={selected.includes(p.abbreviation)} onClick={() => onToggle(p.abbreviation)}
          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onToggle(p.abbreviation); } }}>
          <circle cx={sx(p.values[x.key])} cy={sy(p.values[y.key])} r={11} fill="transparent" />
          <circle cx={sx(p.values[x.key])} cy={sy(p.values[y.key])} r={7} fill={p.color} stroke="#fff" strokeWidth={1.5} />
          <text x={sx(p.values[x.key])} y={sy(p.values[y.key]) - 11} fontSize={12} fontWeight={700} textAnchor="middle"
            fill="var(--color-fg)" paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>
            {short(p.abbreviation)}
          </text>
        </g>
      ))}
      <YouMarker cx={sx(you[x.key])} cy={sy(you[y.key])} r={9} />
    </svg>
  );
}

// Parties x sliders, each cell tinted green when the party is close to you, red when far.
function Heatmap({ dims, you, parties }: { dims: Dimension[]; you: Record<string, number>; parties: Point[] }) {
  const { t } = useTranslation();
  // Green (same as you) -> yellow -> red (1.2 or more apart), strong enough to read at a glance.
  const shade = (gap: number) => {
    const x = Math.min(1, gap / 1.2);
    return x < 0.5
      ? `color-mix(in srgb, #facc15 ${Math.round(x * 200)}%, #22c55e)`
      : `color-mix(in srgb, #ef4444 ${Math.round((x - 0.5) * 200)}%, #facc15)`;
  };
  return (
    <div className="table-wrap">
      <table className="heatmap">
        <thead>
          <tr><th />{dims.map((d) => (
            <th key={d.key} title={`${d.negative} ↔ ${d.positive}`} style={{ borderBottom: `3px solid ${AXIS_COLORS[d.axis][0]}` }}>
              <span>{d.name}</span>
            </th>
          ))}</tr>
        </thead>
        <tbody>
          <tr className="heatmap-you"><th>{t("compass.you")}</th>{dims.map((d) => <td key={d.key}>{fmt(you[d.key])}</td>)}</tr>
          {parties.map((p) => (
            <tr key={p.abbreviation}>
              <th><span className="dot" style={{ background: p.color }} />{short(p.abbreviation)}</th>
              {dims.map((d) => {
                const gap = Math.abs(p.values[d.key] - you[d.key]);
                return <td key={d.key} style={{ background: shade(gap), color: "#0f172a" }}
                  title={`${p.abbreviation} ${fmt(p.values[d.key])} · ${t("compass.you")} ${fmt(you[d.key])}`}>{fmt(p.values[d.key])}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="small muted">{t("compare.heatmapLegend")}</p>
    </div>
  );
}
