import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import More from "./More";
import { Hemicycle } from "./Hemicycle";
import { api, type Choice, type Meta, type Profile, type Results, type Vote } from "../api";

const CHOICES: Choice[] = ["YES", "NO", "ABSTAIN"];
const EXAMPLES = "examples";

const stance = (meta: Meta, v: number) => meta.stanceLabels[String(Math.max(-2, Math.min(2, Math.round(v))))];
const signed = (v: number, digits = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(digits)}`;

interface Props { meta: Meta; profile: Profile; results: Results; onChange: (p: Profile) => void }

export default function Bills({ meta, profile, results, onChange }: Props) {
  const { t, i18n } = useTranslation();
  // Bills by month of their real vote (YYYY-MM); example bills have no date and get their own entry.
  const monthOf = (b: Vote) => b.details?.realVote?.date?.slice(0, 7) ?? EXAMPLES;
  const months = [...new Set(results.votes.map(monthOf).filter((m) => m !== EXAMPLES))].sort().reverse();
  const hasExamples = results.votes.some((b) => monthOf(b) === EXAMPLES);
  // Open on the current month, or the latest month with bills if it has none.
  const thisMonth = new Date().toISOString().slice(0, 7);
  const [month, setMonth] = useState(() => months.includes(thisMonth) ? thisMonth : months[0] ?? EXAMPLES);
  const monthName = (m: string) => m === EXAMPLES ? t("bills.examples")
    : new Intl.DateTimeFormat(i18n.language, { month: "long", year: "numeric" }).format(new Date(`${m}-15`));
  const monthOnly = (m: string) => new Intl.DateTimeFormat(i18n.language, { month: "long" }).format(new Date(`${m}-15`));
  // Years down the far left (plus the example bills); the chosen year's months next to them.
  const years = [...new Set(months.map((m) => m.slice(0, 4)))];
  const year = month === EXAMPLES ? EXAMPLES : month.slice(0, 4);
  // The year whose months the side panel is showing (null: the list of years).
  const [browsing, setBrowsing] = useState<string | null>(() => year === EXAMPLES ? null : year);
  const [shownYear, setShownYear] = useState(year === EXAMPLES ? years[0] ?? "" : year);
  useEffect(() => { if (browsing) setShownYear(browsing); }, [browsing]);
  const countIn = (prefix: string) => results.votes.filter((b) => monthOf(b).startsWith(prefix)).length;
  const shown = results.votes.filter((b) => monthOf(b) === month);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);

  // Clicking the vote you already cast withdraws it (and undoes what the avatar learned).
  const vote = (bill: Vote, choice: Choice) => {
    setBusy(bill.key);
    setError(null);
    api.vote(profile, bill.key, bill.you?.choice === choice ? null : choice)
      .then(onChange)
      .catch((e) => setError(String(e)))
      .finally(() => setBusy(null));
  };
  // "Migration → Restrictive 0.05": which pole a slider moved towards, and by how much.
  const sliderMove = (key: string, delta: number) => {
    const s = meta.axes.flatMap((a) => a.subAxes).find((x) => x.key === key)!;
    return `${s.name} → ${delta > 0 ? s.positive : s.negative} ${Math.abs(delta).toFixed(2)}`;
  };

  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(null);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);
  const bill = results.votes.find((b) => b.key === open) ?? null;

  const yourVote = (b: Vote) => (
    <div className="segmented" role="group" aria-label={t("bills.yourVote")} aria-busy={busy === b.key}
      onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.stopPropagation()}>
      {CHOICES.map((c) => (
        <button key={c} aria-pressed={b.you?.choice === c} disabled={busy !== null}
          title={b.you?.choice === c ? t("bills.withdraw") : undefined} onClick={() => vote(b, c)}>
          {t(`bills.choices.${c}`)}
        </button>
      ))}
    </div>
  );
  const verdict = (b: Vote) => (
    <span className={`vote-choice vote-${b.choice}`} title={t("bills.avatarVote")}>
      {b.mode === "manual" && !b.you ? "?" : t(`bills.choices.${b.choice}`)}
    </span>
  );

  return (
    <div className="stack">
      <div className="page-head">
        <h1>{t("bills.title")}</h1>
        <span className="muted">{t("bills.introShort", { country: meta.country })}</span>
        <More><p>{t("bills.intro", { country: meta.country })}</p><p>{t("bills.learnIntro")}</p></More>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="bills-layout">
      {/* One side panel: the years, sliding over to a year's months (back arrow returns).
          Only choosing a month (or the example bills) changes the bills shown. */}
      <nav className="card bill-nav" aria-label={t("bills.months")}>
        <div className={`bill-nav-track${browsing ? " months" : ""}`}>
          <div className="bill-nav-pane" aria-hidden={browsing ? true : undefined}>
            <span className="small muted bill-months-title">{t("bills.years")}</span>
            {years.map((y) => (
              <button key={y} className="law-item bill-year" aria-current={y === year ? "true" : undefined}
                tabIndex={browsing ? -1 : undefined} onClick={() => setBrowsing(y)}>
                <span className="law-item-name">{y}</span>
                <small>{t("bills.count", { count: countIn(y) })}</small>
                <span className="bill-nav-arrow" aria-hidden="true">›</span>
              </button>
            ))}
            {hasExamples && (
              <button className="law-item" aria-current={month === EXAMPLES ? "true" : undefined}
                tabIndex={browsing ? -1 : undefined} onClick={() => setMonth(EXAMPLES)}>
                <span className="law-item-name">{t("bills.examples")}</span>
                <small>{t("bills.count", { count: countIn(EXAMPLES) })}</small>
              </button>
            )}
          </div>
          <div className="bill-nav-pane" aria-hidden={!browsing || undefined}>
            <button className="bill-nav-back" tabIndex={browsing ? undefined : -1} onClick={() => setBrowsing(null)}
              aria-label={t("bills.backToYears")}>‹ {shownYear}</button>
            {shownYear === thisMonth.slice(0, 4) && !months.includes(thisMonth) && (
              <span className="small muted bill-month-empty" title={t("bills.noneThisMonth")}>{monthOnly(thisMonth)} · 0</span>
            )}
            {months.filter((m) => m.startsWith(shownYear)).map((m) => (
              <button key={m} className="law-item" aria-current={m === month ? "true" : undefined}
                tabIndex={browsing ? undefined : -1} onClick={() => setMonth(m)}>
                <span className="law-item-name">{monthOnly(m)}</span>
                <small>{t("bills.count", { count: countIn(m) })}</small>
              </button>
            ))}
          </div>
        </div>
      </nav>
      <div className="stack bill-month">
      <div className="bill-month-head">
        <h2 className="bill-month-heading">{monthName(month)}</h2>
        {month === EXAMPLES && <p className="muted small" style={{ margin: 0 }}>{t("bills.examplesNote")}</p>}
      </div>
      <div className="bill-list">
        {shown.map((b) => (
          <article key={b.key} className="card bill-card" role="button" tabIndex={0} onClick={() => setOpen(b.key)}
            onKeyDown={(e) => { if (e.key === "Enter") setOpen(b.key); }} aria-label={t("bills.openDetails", { bill: b.title })}>
            <div className="card-header">
              <div>
                {b.details && <span className="badge real-badge">{t("bills.realBill")}</span>}
                <h2>{b.title}</h2>
              </div>
              {verdict(b)}
            </div>
            <p className="muted small bill-topics">
              {b.moves.map((m) => m.group).join(" · ")}
              {b.cost && b.cost.level !== "negligible" && <> · <span className={`cost cost-${b.cost.level}`}>{t(`bills.costLevels.${b.cost.level}`)}</span></>}
            </p>
            {b.redLines.length > 0 && <p className="small"><strong>{t("bills.redLineShort")}</strong></p>}
            <div className="bill-footer">
              <span className="small muted">{t("bills.yourVote")}</span>
              {yourVote(b)}
              <span className="small details-link">{t("bills.details")} ›</span>
            </div>
          </article>
        ))}
      </div>
      </div>
      </div>

      {bill && (
        <div className="modal-backdrop" onClick={() => setOpen(null)}>
          <div className="modal card bill-modal" role="dialog" aria-modal="true" aria-labelledby="bill-title" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div>
                {bill.details && <p className="small muted" style={{ margin: 0 }}>{bill.details.reference}</p>}
                <h2 id="bill-title">{bill.title}</h2>
              </div>
              <button className="btn btn-small" onClick={() => setOpen(null)} autoFocus>{t("simulation.close")}</button>
            </div>
            {bill.details && <p>{bill.details.summary}</p>}

            <div className="bill-verdict">
              {verdict(bill)}
              <span className="small">
                {t("bills.improvement", { score: signed(bill.score) })}{" · "}{t(`bills.modes.${bill.mode}`)}
                {bill.mode === "manual" && ` ${t("bills.suggest", { choice: t(`bills.choices.${bill.choice}`) })}`}
              </span>
            </div>
            {bill.redLines.length > 0 && <p className="small"><strong>{t("bills.redLine", { topics: bill.redLines.join(", ") })}</strong></p>}

            <h3>{t("bills.whatChanges")}</h3>
            <ul className="small">
              {bill.moves.map((m) => (
                <li key={m.group}>
                  <strong>{m.group}</strong>:{" "}
                  {m.strength < 1
                    ? t("bills.pushes", { pct: Math.round(m.strength * 100), from: m.from, to: m.to })
                    : t("bills.switches", { from: m.from, to: m.to })}{" "}
                  <span className="muted">({m.from}: {stance(meta, m.fromStance)} · {m.to}: {stance(meta, m.toStance)})</span>
                </li>
              ))}
            </ul>
            <More label={t("bills.directionHelpLabel")}>{t("bills.directionHelp")}</More>
            {bill.details && <More label={t("bills.howModelled")}>{bill.details.changes}</More>}

            {bill.cost && (
              <>
                <h3>{t("bills.budget")}</h3>
                <p className="small">
                  <span className={`cost cost-${bill.cost.level}`}>{t(`bills.costLevels.${bill.cost.level}`)}</span>{" "}
                  {t("bills.costValue", { value: signed(bill.cost.gdp, 2) })}
                  {bill.cost.effect !== 0 && <> · {t("bills.costEffect", { value: signed(bill.cost.effect) })}</>}
                </p>
                <More>{t("bills.costHelp")}</More>
              </>
            )}

            <div className="bill-your-vote">
              <span className="small"><strong>{t("bills.yourVote")}</strong></span>
              {yourVote(bill)}
            </div>
            {bill.you && (
              <p className="small">
                {bill.you.choice === bill.you.avatar ? t("bills.approved") : t("bills.overrode", { avatar: t(`bills.choices.${bill.you.avatar}`) })}{" "}
                {bill.you.choice !== bill.you.avatar && (bill.you.learnedTopics.length
                  ? t("bills.learned", { topics: bill.you.learnedTopics.join(", ") }) : t("bills.notLearned"))}{" "}
                {Object.keys(bill.you.sliders).length > 0 && t("bills.drifted", {
                  sliders: Object.entries(bill.you.sliders).map(([k, v]) => sliderMove(k, v)).join(", "),
                })}
              </p>
            )}

            {bill.details && (
              <div className="grid grid-2 pros-cons">
                <div>
                  <h3 className="pro">{t("bills.pros")}</h3>
                  <ul className="small">{bill.details.pros.map((x) => <li key={x}>{x}</li>)}</ul>
                </div>
                <div>
                  <h3 className="con">{t("bills.cons")}</h3>
                  <ul className="small">{bill.details.cons.map((x) => <li key={x}>{x}</li>)}</ul>
                </div>
              </div>
            )}
            {bill.details && (
              <>
                <h3>{t("bills.examples")}</h3>
                <ul className="small">{bill.details.examples.map((x) => <li key={x}>{x}</li>)}</ul>
              </>
            )}

            <h3>{t("bills.parliament")}</h3>
            {bill.details?.realVote && (
              <>
                <p className="small"><strong>{t("bills.realVote", { result: t(`bills.results.${bill.details.realVote.result}`), date: bill.details.realVote.date })}</strong></p>
                <Hemicycle colors={Object.fromEntries(bill.partyVotes.map((p) => [p.abbreviation, p.color ?? "#94a3b8"]))}
                  byParty={bill.partyVotes.map((p) => ({
                    abbreviation: p.abbreviation, seats: p.seats,
                    choice: (CHOICES.find((c) => bill.details!.realVote![c].includes(p.abbreviation)) ?? "ABSTAIN") as Choice,
                  }))} />
              </>
            )}
            <p className="small muted" style={{ margin: "0.75rem 0 0" }}>{t("bills.predicted")}</p>
            {!bill.details?.realVote && (
              <Hemicycle colors={Object.fromEntries(bill.partyVotes.map((p) => [p.abbreviation, p.color ?? "#94a3b8"]))}
                byParty={bill.partyVotes.map(({ abbreviation, seats, choice }) => ({ abbreviation, seats, choice }))} />
            )}
            <ul className="vote-parties">
              {bill.partyVotes.map((p) => (
                <li key={p.abbreviation}>
                  <span className="dot" style={{ background: p.color ?? "#94a3b8" }} />
                  <strong>{p.abbreviation}</strong> <span className={`vote-word vote-${p.choice}`}>{t(`bills.choices.${p.choice}`)}</span>
                </li>
              ))}
            </ul>

            {bill.details && bill.details.sources.length > 0 && (
              <>
                <h3>{t("bills.sources")}</h3>
                <ul className="small sources">
                  {bill.details.sources.map((url) => (
                    <li key={url}><a href={url} target="_blank" rel="noopener noreferrer">{new URL(url).hostname.replace(/^www\./, "")}</a></li>
                  ))}
                </ul>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
