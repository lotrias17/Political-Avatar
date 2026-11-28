import type React from "react";
import { useTranslation } from "react-i18next";
import type { Meta, RandomRespondent, Results } from "../api";
import { useState } from "react";
import { PartySelector } from "./Compass";
import Comparison from "./Comparison";
import { AXIS_COLORS } from "../colors";
import More from "./More";
import Carousel from "./Carousel";
import { score } from "../format";
import { useExpandable } from "./Expandable";

interface Props {
  meta: Meta; results: Results; respondent: RandomRespondent | null;
  onEditPositions: (group?: string) => void; onNewRandom: () => void;
}

const pct = (x: number) => `${Math.round(x * 100)}%`;
// Share of the left (negative) pole for a score in [-1, 1].
const leftShare = (score: number) => (1 - score) / 2;

export default function ResultsView({ meta, results, respondent, onEditPositions, onNewRandom }: Props) {
  const { t } = useTranslation();
  const { profile } = results;
  // Parties highlighted on the compass and the Development strip (click again to deselect).
  const [selected, setSelected] = useState<string[]>([]);
  // Detail hidden by default, behind a button each.
  const [showSliders, setShowSliders] = useState(false);
  const [showExamples, setShowExamples] = useState(false);
  const [showAllSeated, setShowAllSeated] = useState(false);
  const [showUnseated, setShowUnseated] = useState(false);
  const [showAllIdeologies, setShowAllIdeologies] = useState(false);
  const TOP_PARTIES = 5;
  const partiesX = useExpandable(), ideologiesX = useExpandable(), valuesX = useExpandable();
  const selection = {
    selected,
    onToggle: (p: string) => setSelected(selected.includes(p) ? selected.filter((x) => x !== p) : [...selected, p]),
    onClear: () => setSelected([]),
  };
  const seated = results.parties.filter((p) => p.seats > 0);
  const others = results.parties.filter((p) => p.seats === 0);
  const fewOpinions = !profile.ideology && results.opinions < 10;

  return (
    <div className="stack">
      <div className="results-head">
        <div className="page-head">
          <h1>{t("results.title")}</h1>
          <span className="muted">
            {profile.ideology
              ? t("results.startedFrom", { ideology: results.ideologyName })
              : t("results.answered", {
                answered: results.answered, total: profile.answers.length, set: t(`results.sets.${profile.question_set}`),
              })}
          </span>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {respondent && <button className="btn btn-primary" onClick={onNewRandom}>{t("results.newRandom")}</button>}
          <button className="btn" onClick={() => onEditPositions()}>{t("results.reviewPositions")}</button>
        </div>
      </div>

      {/* The three parts side by side, one in front and the others peeking in. */}
      <Carousel storageKey="political-avatar.results-panel"
        labels={[t("compare.yourPosition"), t("results.values"), t("results.partiesTab"), t("results.ideologiesTab")]}>
      <Comparison meta={meta} results={results} selected={selected} onToggle={selection.onToggle}>
        <PartySelector results={results} {...selection} />
      </Comparison>
      {valuesX.wrap(<section className="card" aria-labelledby="values-heading">
        <div className="card-header">
          <h2 id="values-heading">{t("results.values")}</h2>
          <div className="topic-actions">
            <button className="btn btn-small" aria-expanded={showExamples} onClick={() => setShowExamples(!showExamples)}>
              {showExamples ? t("results.hideExamples") : t("results.showExamples")}
            </button>
            <button className="btn btn-small" aria-expanded={showSliders} onClick={() => setShowSliders(!showSliders)}>
              {showSliders ? t("results.hideSliders") : t("results.showSliders")}
            </button>
            {valuesX.button}
          </div>
        </div>
        <More>{t("results.valuesNote")}</More>
        <div className="grid grid-2">
          {meta.axes.map((axisMeta) => {
            const axis = results.axes.find((a) => a.key === axisMeta.key)!;
            const left = leftShare(axis.score);
            const [negColor, posColor] = AXIS_COLORS[axis.key];
            const twoTone = { background: posColor };
            return (
              <div key={axis.key} className="axis">
                <div className="axis-head"><h3>{axisMeta.name}</h3>
                  <span className="badge lean-badge" style={{ "--lean": left >= 0.5 ? negColor : posColor } as React.CSSProperties}>{axis.label}</span></div>
                <div className="bar" role="img" style={twoTone}
                  aria-label={`${axisMeta.negative} ${pct(left)}, ${axisMeta.positive} ${pct(1 - left)}`}>
                  <div className="fill" style={{ width: pct(left), background: negColor }} />
                </div>
                <div className="poles">
                  <span className={left >= 0.5 ? "pole-lean" : "pole-other"} style={{ color: left >= 0.5 ? negColor : undefined }}>
                    <span className="dot" style={{ background: negColor }} />{axisMeta.negative} {pct(left)}</span>
                  <span className={left < 0.5 ? "pole-lean" : "pole-other"} style={{ color: left < 0.5 ? posColor : undefined }}>
                    {pct(1 - left)} {axisMeta.positive}<span className="dot" style={{ background: posColor, marginLeft: 6 }} /></span>
                </div>
                {showExamples && (
                  <ul className="value-examples">
                    {axis.examples.length === 0 && <li className="muted small">{t("results.noExamples")}</li>}
                    {axis.examples.map((e) => (
                      <li key={e.group}>
                        <button className="link-btn" onClick={() => onEditPositions(e.group)} title={t("results.openTopic")}>{e.topic}</button>
                        {": "}<strong style={{ color: `color-mix(in srgb, ${left >= 0.5 ? negColor : posColor} 65%, var(--color-fg))` }}>{e.prefer}</strong>
                        {" "}<span className="muted">{t("results.ratherThan", { option: e.over })}</span>
                        {e.stated && <span className="muted" title={t("results.statedTitle")}> ✎</span>}
                      </li>
                    ))}
                  </ul>
                )}
                {showSliders && <div className="sub-axes">
                  {axisMeta.subAxes.map((s) => {
                    const share = leftShare(axis.subAxes.find((x) => x.key === s.key)!.score);
                    const lean = share >= 0.5 ? `${pct(share)} ${s.negative}` : `${pct(1 - share)} ${s.positive}`;
                    return (
                      <div key={s.key} className="sub-axis">
                        <div>
                          <div className="sub-name">{s.name}</div>
                          <div className="sub-lean" style={{ color: share >= 0.5 ? negColor : posColor }}>
                            <span className="dot" style={{ background: share >= 0.5 ? negColor : posColor }} />{lean}
                          </div>
                        </div>
                        <div>
                          <div className="bar sub" role="img" style={twoTone}
                            aria-label={`${s.name}: ${s.negative} ${pct(share)}, ${s.positive} ${pct(1 - share)}`}>
                            <div className="fill" style={{ width: pct(share), background: negColor }} />
                          </div>
                          <div className="poles small">
                            <span className={share >= 0.5 ? "pole-lean" : "pole-other"} style={{ color: share >= 0.5 ? negColor : undefined }}>{s.negative}</span>
                            <span className={share < 0.5 ? "pole-lean" : "pole-other"} style={{ color: share < 0.5 ? posColor : undefined }}>{s.positive}</span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>}
              </div>
            );
          })}
        </div>
      </section>)}
      {partiesX.wrap(<section className="card" aria-labelledby="parties-heading">
        <div className="card-header">
          <h2 id="parties-heading">{t("results.partiesShort")} <span className="muted small">· {meta.country}</span></h2>
          {partiesX.button}
        </div>
        {fewOpinions && (
          <p className="notice small">{t("results.fewOpinions")}</p>
        )}
        <More>{t("results.partiesNote")}</More>
        <PartyList parties={showAllSeated ? seated : seated.slice(0, TOP_PARTIES)} />
        <div className="list-toggles">
          {seated.length > TOP_PARTIES && (
            <button className="btn btn-small" aria-expanded={showAllSeated} onClick={() => setShowAllSeated(!showAllSeated)}>
              {showAllSeated ? t("results.showFewerParties", { count: TOP_PARTIES })
                : t("results.showAllSeated", { count: seated.length })}
            </button>
          )}
          {others.length > 0 && (
            <button className="btn btn-small" aria-expanded={showUnseated} onClick={() => setShowUnseated(!showUnseated)}>
              {showUnseated ? t("results.hideUnseated") : t("results.showUnseated", { count: others.length })}
            </button>
          )}
        </div>
        {showUnseated && others.length > 0 && (
          <>
            <h3 style={{ marginTop: "1rem" }}>{t("results.notInParliament")}</h3>
            <PartyList parties={others} />
          </>
        )}
      </section>)}
      {ideologiesX.wrap(<section className="card" aria-labelledby="ideologies-heading">
        <div className="card-header">
          <h2 id="ideologies-heading">{t("results.ideologies")}</h2>
          {ideologiesX.button}
        </div>
        <More>{t("results.ideologiesNote")}</More>
        {results.ideologies.slice(0, showAllIdeologies ? undefined : TOP_PARTIES).map((i) => (
          <MatchRow key={i.name} title={i.name} subtitle={i.family} value={i.match}
            color={meta.familyColors[i.family]} />
        ))}
        {results.ideologies.length > TOP_PARTIES && (
          <div className="list-toggles">
            <button className="btn btn-small" aria-expanded={showAllIdeologies} onClick={() => setShowAllIdeologies(!showAllIdeologies)}>
              {showAllIdeologies ? t("results.showTopIdeologies", { count: TOP_PARTIES }) : t("results.showAllIdeologies", { count: results.ideologies.length })}
            </button>
          </div>
        )}
      </section>)}
      </Carousel>

    </div>
  );
}

// One row of a match list (parties and ideologies look the same): name and a
// subtitle, a bar in the item's colour, the percentage, and optional details.
function MatchRow({ title, subtitle, value, color, badge, details }: {
  title: string; subtitle: string; value: number; color?: string; badge?: React.ReactNode; details?: React.ReactNode;
}) {
  return (
    <div className="match-row">
      <div className="match-label">
        <strong>{title}</strong>{badge}
        <div className="name">{subtitle}</div>
      </div>
      <div className="match-bar">
        {/* Diverging bar: the centre is 0, filling right for positive, left for negative. */}
        <div className="bar diverging" role="img" aria-label={`${title}: ${score(value)}`}>
          <div className={`fill${value < 0 ? " negative" : ""}`} style={{
            left: `${50 + Math.min(0, value) * 50}%`, width: `${Math.abs(value) * 50}%`,
            background: value < 0 ? undefined : color }} />
        </div>
        {details && <div className="name">{details}</div>}
      </div>
      <strong className={`match-pct${value < 0 ? " negative" : ""}`}>{score(value)}</strong>
    </div>
  );
}

function PartyList({ parties }: { parties: Results["parties"] }) {
  const { t } = useTranslation();
  return (
    <div>
      {parties.map((p) => (
        <MatchRow key={p.abbreviation} title={p.abbreviation} value={p.total} color={p.color ?? undefined}
          subtitle={`${p.name} · ${p.seats ? t("results.seats", { count: p.seats }) : t("results.noSeats")}`}
          badge={p.estimated ? <span className="badge" title={t("results.estimateTitle")}> {t("results.estimate")}</span> : undefined}
          details={<>
            {t("results.valuesPositions", { values: score(p.values), positions: score(p.laws) })}
            {p.redLines.length > 0 && <> · <strong>{t("results.redLines", { topics: p.redLines.join(", ") })}</strong></>}
          </>} />
      ))}
    </div>
  );
}
