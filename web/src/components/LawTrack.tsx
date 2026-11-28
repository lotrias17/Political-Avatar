import { useTranslation } from "react-i18next";
import type { LawGroupMeta } from "../api";
import { AXIS_COLORS } from "../colors";
import { YouMarker } from "./Compass";

// A topic drawn as one track per slider it depends on (main slider first).
// On each track the options are stops at their value on that slider; markers
// show your value on the slider and where the law stands, on paper and in
// practice (a law can sit part of the way between two stops, or be only partly
// applied, which pulls it towards a weaker stop). Options close together are
// stacked above and below the line instead of drawn on top of each other.
interface Props {
  group: LawGroupMeta;
  chosen: string;           // the option your avatar prefers
  current: string;          // the option in force
  scores: Record<string, number>;                                    // your value per slider
  law: Record<string, { paper: number; practice: number }>;          // the law per slider
  country: string;
  sliderName: (key: string) => string;
  onPick: (option: string) => void;
}

export default function LawTrack({ group, chosen, current, scores, law, country, sliderName, onPick }: Props) {
  const { t } = useTranslation();
  const moved = group.tracks.some((tr) => Math.abs(law[tr.slider].paper - law[tr.slider].practice) > 0.01);
  return (
    <figure className="law-track">
      {group.tracks.map((tr, i) => (
        <Track key={tr.slider} group={group} slider={tr.slider} main={i === 0} chosen={chosen} current={current}
          title={i === 0
            ? t("positions.track.slider", { slider: sliderName(tr.slider) })
            : t("positions.track.alsoSlider", { slider: sliderName(tr.slider), weight: Math.round(tr.weight * 100) })}
          you={scores[tr.slider] ?? 0} paper={law[tr.slider].paper} practice={law[tr.slider].practice}
          country={country} onPick={onPick} />
      ))}
      <figcaption className="track-legend small muted">
        <span><span className="legend-you" /> {t("positions.track.you")}</span>
        <span><span className="legend-chosen" /> {t("positions.track.chosen")}</span>
        <span><span className="legend-law" /> {t("positions.track.law", { country })}</span>
        {moved && <span><span className="legend-paper" /> {t("positions.track.paper", { country })}</span>}
      </figcaption>
    </figure>
  );
}

const W = 800, PAD = 70, STACK = 19, GAP = 20;

function Track({ group, slider, main, chosen, current, title, you, paper, practice, country, onPick }: {
  group: LawGroupMeta; slider: string; main: boolean; chosen: string; current: string; title: string;
  you: number; paper: number; practice: number; country: string; onPick: (option: string) => void;
}) {
  const { t } = useTranslation();
  const tr = group.tracks.find((x) => x.slider === slider)!;
  const x = (v: number) => PAD + ((Math.max(-1, Math.min(1, v)) + 1) / 2) * (W - 2 * PAD);
  const [neg, pos] = AXIS_COLORS[tr.axis] ?? ["#888", "#888"];

  // Stops closer than GAP form a cluster; its members are stacked off the line
  // (on it, above, below, further above...), each on a stem from its true position.
  type Placed = { o: LawGroupMeta["options"][number]; sx: number; sy: number };
  const stops = [...group.options].sort((a, b) => a.position[slider] - b.position[slider]);
  const placed: Placed[] = [];
  let cluster: Placed[] = [];
  const flush = () => {
    const ordered = [...cluster].sort((a, b) =>
      Number(b.o.key === chosen) - Number(a.o.key === chosen) || Number(b.o.key === current) - Number(a.o.key === current));
    ordered.forEach((p, k) => { p.sy = k === 0 ? 0 : (k % 2 ? -1 : 1) * Math.ceil(k / 2) * STACK; });
    placed.push(...cluster);
    cluster = [];
  };
  for (const o of stops) {
    const sx = x(o.position[slider]);
    if (cluster.length && sx - cluster[cluster.length - 1].sx > GAP) flush();
    cluster.push({ o, sx, sy: 0 });
  }
  flush();

  // Labels go in rows beyond everything stacked, avoiding overlaps.
  const reach = Math.max(0, ...placed.map((p) => Math.abs(p.sy)));
  const rows = [-(reach + 22), reach + 34, -(reach + 42), reach + 54, -(reach + 62), reach + 74];
  const rowEnd = rows.map(() => -Infinity);
  const labels = placed.map((p) => {
    const width = p.o.name.length * (main ? 6.6 : 6) + 10;
    const cx = Math.max(PAD - 40 + width / 2, Math.min(W - PAD + 40 - width / 2, p.sx));
    // No free row: the label is left out (the stop still has a tooltip).
    const row = rows.findIndex((_, i) => rowEnd[i] < cx - width / 2);
    if (row >= 0) rowEnd[row] = cx + width / 2;
    return { ...p, cx, ly: row >= 0 ? rows[row] : null };
  });
  const used = labels.flatMap((l) => (l.ly === null ? [] : [l.ly]));
  const top = Math.min(-34 - reach, ...used.map((y) => y - 16)) - 6;
  const bottom = Math.max(18 + reach, ...used.map((y) => y + 6)) + 24;
  const moved = Math.abs(paper - practice) > 0.01;
  const lawY = -reach - 14;

  return (
    <div className={`track-row${main ? " main" : ""}`}>
      <div className="track-slider small"><strong>{title}</strong></div>
      <svg viewBox={`0 ${top} ${W} ${bottom - top}`} role="img" aria-label={`${title}: ${tr.negative} – ${tr.positive}`}>
        <defs>
          <linearGradient id={`track-${group.key}-${slider}`}><stop offset="0%" stopColor={neg} /><stop offset="100%" stopColor={pos} /></linearGradient>
        </defs>
        <rect x={PAD} y={-4} width={W - 2 * PAD} height={8} rx={4} fill={`url(#track-${group.key}-${slider})`} opacity={0.75} />
        <text x={PAD} y={bottom - 6} fontSize={13} fontWeight={700} fill={neg}>← {tr.negative}</text>
        <text x={W - PAD} y={bottom - 6} fontSize={13} fontWeight={700} fill={pos} textAnchor="end">{tr.positive} →</text>

        {/* The law in practice, and on paper when enforcement pulls it elsewhere. */}
        {moved && <line x1={x(paper)} y1={lawY - 2} x2={x(practice)} y2={lawY - 2} stroke="var(--color-yes)" strokeWidth={2} strokeDasharray="4 3" />}
        {moved && <path d={`M${x(paper) - 7},${lawY - 8} h14 l-7,10 z`} fill="var(--color-card)" stroke="var(--color-yes)" strokeWidth={2}>
          <title>{t("positions.track.paper", { country })}</title></path>}
        <path d={`M${x(practice) - 8},${lawY - 10} h16 l-8,12 z`} fill="var(--color-yes)">
          <title>{t("positions.track.law", { country })}</title>
        </path>

        {labels.map(({ o, sx, sy, cx, ly }) => {
          const isChosen = o.key === chosen, isCurrent = o.key === current;
          const v = o.position[slider];
          return (
            <g key={o.key} className="track-stop" onClick={() => onPick(o.key)} role="button" tabIndex={0}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(o.key); } }}>
              <title>{`${o.name}: ${v > 0 ? "+" : ""}${v.toFixed(2)}${o.description ? ` — ${o.description}` : ""}`}</title>
              {sy !== 0 && <line x1={sx} y1={0} x2={sx} y2={sy} stroke="var(--color-muted-fg)" strokeWidth={1} />}
              {ly !== null && <line x1={sx} y1={ly < 0 ? ly + 5 : ly - 13} x2={sx} y2={ly < 0 ? Math.min(sy, 0) - 8 : Math.max(sy, 0) + 8}
                stroke="var(--color-border)" strokeWidth={1} />}
              <circle cx={sx} cy={sy} r={isChosen ? 8 : 6.5}
                fill={isChosen ? "var(--color-accent)" : "var(--color-card)"}
                stroke={isCurrent ? "var(--color-yes)" : isChosen ? "var(--color-accent)" : "var(--color-muted-fg)"}
                strokeWidth={isCurrent ? 3 : 1.5} />
              {ly !== null && (
                <text x={cx} y={ly} textAnchor="middle" fontSize={main ? 12.5 : 11.5} fontWeight={isChosen || isCurrent ? 800 : 500}
                  fill={isChosen ? "var(--color-accent)" : "var(--color-fg)"}
                  paintOrder="stroke" stroke="var(--color-card)" strokeWidth={3}>{o.name}</text>
              )}
            </g>
          );
        })}
        <YouMarker cx={x(you)} cy={0} r={main ? 9 : 8} />
      </svg>
    </div>
  );
}
