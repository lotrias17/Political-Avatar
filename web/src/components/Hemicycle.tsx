import { useTranslation } from "react-i18next";
import type { Choice, SimulationResult } from "../api";

const CHOICES: Choice[] = ["YES", "ABSTAIN", "NO"];
const VOTE_COLORS: Record<Choice, string> = { YES: "var(--color-yes)", ABSTAIN: "var(--color-abstain)", NO: "var(--color-no)" };

// A hemicycle: one dot per seat, coloured by party, grouped by how the party voted.
export function Hemicycle({ byParty, colors }: {
  byParty: SimulationResult["bills"][number]["byParty"]; colors: Record<string, string>;
}) {
  const { t } = useTranslation();
  const total = byParty.reduce((s, p) => s + p.seats, 0);
  const rows = Math.max(4, Math.round(Math.sqrt(total / 9)));
  const W = 520, CX = W / 2, CY = 250, R0 = 90, R1 = 230;
  const radii = Array.from({ length: rows }, (_, i) => R0 + ((R1 - R0) * i) / (rows - 1));
  const sum = radii.reduce((a, b) => a + b, 0);
  const counts = radii.map((r) => Math.round((total * r) / sum));
  counts[rows - 1] += total - counts.reduce((a, b) => a + b, 0);
  const seats = radii.flatMap((r, i) => Array.from({ length: counts[i] }, (_, j) => {
    const a = Math.PI - (Math.PI * (j + 0.5)) / counts[i];
    return { x: CX + r * Math.cos(a), y: CY - r * Math.sin(a), a };
  })).sort((p, q) => q.a - p.a);
  // Seats in order: YES, ABSTAIN, NO; within each, largest party first.
  const order = [...byParty].sort((p, q) => CHOICES.indexOf(p.choice) - CHOICES.indexOf(q.choice) || q.seats - p.seats)
    .flatMap((p) => Array.from({ length: p.seats }, () => p));
  const dot = Math.max(2.2, Math.min(7, 900 / total));
  const tally = (c: Choice) => byParty.filter((p) => p.choice === c).reduce((s, p) => s + p.seats, 0);
  return (
    <div>
      <svg viewBox={`0 0 ${W} ${CY + 14}`} className="compare-svg" role="img"
        aria-label={CHOICES.map((c) => `${t(`bills.choices.${c}`)} ${tally(c)}`).join(", ")}>
        {seats.map((s, i) => order[i] && (
          <circle key={i} cx={s.x} cy={s.y} r={dot} fill={colors[order[i].abbreviation] ?? "#94a3b8"}
            stroke={VOTE_COLORS[order[i].choice]} strokeWidth={dot > 4 ? 2 : 1.2}>
            <title>{`${order[i].abbreviation}: ${t(`bills.choices.${order[i].choice}`)}`}</title>
          </circle>
        ))}
        <text x={CX} y={CY - 30} textAnchor="middle" fontSize={26} fontWeight={800} fill="var(--color-fg)">
          {tally("YES")} – {tally("NO")}
        </text>
        <text x={CX} y={CY - 6} textAnchor="middle" fontSize={13} fill="var(--color-muted-fg)">
          {t("simulation.hemicycleTally", { abstain: tally("ABSTAIN") })}
        </text>
      </svg>
      <ul className="vote-parties">
        {[...byParty].sort((p, q) => q.seats - p.seats).map((p) => (
          <li key={p.abbreviation}>
            <span className="dot" style={{ background: colors[p.abbreviation] ?? "#94a3b8" }} />
            <strong>{p.abbreviation}</strong> ({p.seats}) <span className={`vote-word vote-${p.choice}`}>{t(`bills.choices.${p.choice}`)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
