import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { Delegation, Meta, Profile, Results } from "../api";
import { Icon } from "./Icon";
import More from "./More";
import LawTrack from "./LawTrack";

interface Props { meta: Meta; profile: Profile; results: Results; onChange: (p: Profile) => void; initialGroup?: string }

const STANCES = [2, 1, 0, -1, -2];
const SALIENCE = [1, 2, 3, 4, 5];


export default function LawEditor({ meta, profile, results, onChange, initialGroup }: Props) {
  const { t } = useTranslation();
  // Categories are translated, so remember the index (survives a language change).
  const start = meta.lawGroups.find((g) => g.key === initialGroup) ?? meta.lawGroups[0];
  const [categoryIndex, setCategoryIndex] = useState(Math.max(0, meta.categories.indexOf(start.category)));
  const category = meta.categories[categoryIndex];
  const [selected, setSelected] = useState(start.key);
  const group = meta.lawGroups.find((g) => g.key === selected)!;
  const chooseCategory = (c: string) => {
    setCategoryIndex(meta.categories.indexOf(c));
    setSelected(meta.lawGroups.find((g) => g.category === c)!.key);
  };
  const position = results.laws.find((l) => l.group === selected)!;
  const optionName = (groupKey: string, optionKey: string) =>
    meta.lawGroups.find((g) => g.key === groupKey)!.options.find((o) => o.key === optionKey)!.name;

  const update = (change: (p: Profile) => void) => {
    const next: Profile = structuredClone(profile);
    change(next);
    onChange(next);
  };
  // Clicking the stance you already gave removes it (back to the avatar's estimate).
  const setStance = (option: string, value: number) => update((p) => {
    const stances = { ...(p.law_stances[selected] ?? {}) };
    if (stances[option] === value) delete stances[option];
    else stances[option] = value;
    if (Object.keys(stances).length) p.law_stances[selected] = stances;
    else delete p.law_stances[selected];
  });
  // Clicking the value you already chose removes it (back to the default).
  const setSalience = (value: number) => update((p) => {
    if (p.salience[selected] === value) delete p.salience[selected];
    else p.salience[selected] = value;
  });
  const setDelegation = (value: Delegation) => update((p) => {
    if (p.delegation[selected] === value) delete p.delegation[selected];
    else p.delegation[selected] = value;
  });
  const toggleDealbreaker = () => update((p) => {
    const current = p.dealbreakers ?? [];  // profiles saved before red lines existed have none
    p.dealbreakers = current.includes(selected) ? current.filter((g) => g !== selected) : [...current, selected];
  });
  // Care points: salience n costs n², within a fixed budget (quadratic voting).
  const used = results.laws.reduce((sum, l) => sum + l.salience ** 2, 0);
  const affordable = (s: number) => used - position.salience ** 2 + s ** 2 <= meta.salienceBudget;
  const reset = () => update((p) => {
    p.dealbreakers = (p.dealbreakers ?? []).filter((g) => g !== selected);
    delete p.law_stances[selected];
    delete p.salience[selected];
    delete p.delegation[selected];
  });

  const [openOption, setOpenOption] = useState<string | null>(null);
  const [navOpen, setNavOpen] = useState(false);
  // The slider tracks above each topic: hidden by default, remembered per browser.
  const [showTracks, setShowTracks] = useState(() => {
    try { return localStorage.getItem("political-avatar.tracks") === "on"; } catch { return false; }
  });
  const toggleTracks = () => {
    setShowTracks(!showTracks);
    try { localStorage.setItem("political-avatar.tracks", showTracks ? "off" : "on"); } catch { /* storage unavailable */ }
  };
  // Names of sliders (and broad axes).
  const sliderName = (key: string) => meta.axes.find((a) => a.key === key)?.name
    ?? meta.axes.flatMap((a) => a.subAxes).find((x) => x.key === key)?.name ?? key;
  const fmt = (v: number) => `${v > 0.005 ? "+" : v < -0.005 ? "−" : ""}${Math.abs(v).toFixed(2)}`;
  const signed = (v: number) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}`;

  return (
    <div className="stack positions">
      <div className="page-head">
        <h1>{t("positions.title")}</h1>
        <span className="muted">{t("positions.introShort")}</span>
        <More inline>{t("positions.intro")} {t("positions.legendNote")}</More>
      </div>
      <div className="laws-layout">
        {/* Phones: the list folds away behind this button showing the current topic. */}
        <button className="law-nav-toggle card" aria-expanded={navOpen} onClick={() => setNavOpen(!navOpen)}>
          <span className="small muted">{category}</span>
          <strong>{group.name}</strong>
          <span aria-hidden="true">{navOpen ? "▴" : "▾"}</span>
        </button>
        {/* Categories down the side; the chosen one opens to list its topics. */}
        <nav className={`card law-nav law-list${navOpen ? " open" : ""}`} aria-label={t("positions.categories")}>
          {meta.categories.map((c) => (
            <div key={c} className={`law-category${c === category ? " open" : ""}`}>
              <button className="law-category-name" aria-expanded={c === category} onClick={() => chooseCategory(c)}>
                <span>{c}</span>
                <span className="muted small">{meta.lawGroups.filter((g) => g.category === c).length}</span>
              </button>
              {c === category && meta.lawGroups.filter((g) => g.category === c).map((g) => {
            const pos = results.laws.find((l) => l.group === g.key)!;
            return (
              <button key={g.key} className="law-item" aria-current={g.key === selected ? "true" : undefined}
                onClick={() => { setSelected(g.key); setNavOpen(false); }}>
                <span className="law-item-name">{g.name}{pos.stated && " ✎"}{pos.dealbreaker && " ⛔"}</span>
                <small>{optionName(g.key, pos.preferred)}
                  {pos.preferred !== pos.current && <span className="differs" title={t("positions.differsTitle", { country: meta.country })}> ≠ {t("positions.lawShort")}</span>}</small>
              </button>
            );
          })}
            </div>
          ))}
        </nav>

        <section className="card topic-card" aria-labelledby="group-heading">
          <div className="card-header">
            <h2 id="group-heading">{group.name}</h2>
            <div className="topic-actions">
              <button className="btn btn-small" aria-expanded={showTracks} onClick={toggleTracks}>
                {showTracks ? t("positions.hideSliders") : t("positions.showSliders")}
              </button>
              <button className="btn btn-small" aria-pressed={position.dealbreaker} onClick={toggleDealbreaker}
                title={t("positions.redLineHelp")}>
                {position.dealbreaker ? t("positions.redLineOn") : t("positions.redLineOff")}
              </button>
              <button className="btn btn-small" onClick={reset} title={t("positions.reset")}
                disabled={!position.stated && !profile.salience[selected] && !profile.delegation[selected] && !position.dealbreaker}>
                <Icon name="reset" size={14} /> {t("positions.resetShort")}
              </button>
            </div>
          </div>

          {showTracks && <LawTrack group={group} chosen={position.preferred} current={position.current} country={meta.country} sliderName={sliderName}
            scores={position.scores} law={position.track}
            onPick={(key) => { setOpenOption(key); document.getElementById(`option-${key}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); }} />}
          <div className="choice-summary" aria-live="polite">
            <span className="muted small">{t("positions.choice")}{" · "}
              <span className={`confidence confidence-${position.confidence.level}`} title={t("positions.confidenceHelp")}>
                {t(`positions.confidence.${position.confidence.level}`)}
              </span>
            </span>
            <strong>{optionName(selected, position.preferred)}</strong>
            <span className="muted small">
              {position.preferred === position.current
                ? t("positions.sameAsCurrent", { country: meta.country })
                : t("positions.currentIs", { country: meta.country, option: optionName(selected, position.current) })}
            </span>
            {position.progress && (
              <LawMeter label={t("positions.progress", { from: optionName(selected, position.current), to: optionName(selected, position.progress.towards) })}
                value={position.progress.share} help={t("positions.progressHelp")} />
            )}
            {position.enforcement && (
              <LawMeter label={t("positions.enforcement", { fallback: optionName(selected, position.enforcement.fallback) })}
                value={position.enforcement.level} help={position.enforcement.note} source={position.enforcement.source} />
            )}
          </div>

          <div className="topic-settings">
            <div className="setting-row">
              <span id="salience-label" className="setting-label">{t("positions.care")}</span>
              <div className="segmented" role="group" aria-labelledby="salience-label">
                {SALIENCE.map((s) => (
                  <button key={s} aria-pressed={profile.salience[selected] === s}
                    disabled={!affordable(s)}
                    data-default={profile.salience[selected] === undefined && position.salience === s ? "" : undefined}
                    title={profile.salience[selected] === s ? t("positions.removeChoice")
                      : !affordable(s) ? t("positions.overBudget") : undefined}
                    onClick={() => setSalience(s)}>{s}</button>
                ))}
              </div>
              <span className="muted small">{t("positions.points", { used, total: meta.salienceBudget })}</span>
              {!affordable(Math.min(5, position.salience + 1)) && position.salience < 5 && (
                <span className="small budget-full">{t("positions.budgetFull")}</span>
              )}
            </div>
            <div className="setting-row">
              <span id="delegation-label" className="setting-label">{t("positions.whoVotes")}</span>
              <div className="segmented" role="group" aria-labelledby="delegation-label">
                {meta.delegationModes.map((m) => (
                  <button key={m.key} aria-pressed={profile.delegation[selected] === m.key}
                    data-default={profile.delegation[selected] === undefined && position.delegation === m.key ? "" : undefined}
                    title={t(`delegation.${m.key}.text`)}
                    onClick={() => setDelegation(m.key)}>
                    {t(`delegation.${m.key}.label`)}
                  </button>
                ))}
              </div>
              {position.suggestedDelegation !== position.delegation && (
                <button className="btn btn-small" onClick={() => setDelegation(position.suggestedDelegation)}
                  title={t("positions.suggestion", { mode: t(`delegation.${position.suggestedDelegation}.label`) })}>
                  {t("positions.useSuggestionShort", { mode: t(`delegation.${position.suggestedDelegation}.label`) })}
                </button>
              )}
            </div>
            <p className="tradeoff small">{t("positions.budgetTradeoff")}</p>
            <More>
              <p>{t("positions.careNote")} {t("positions.defaultNote")}</p>
              <p>{t("positions.budget", { used, total: meta.salienceBudget })}</p>
              <p>{t(`delegation.${position.delegation}.text`)}</p>
            </More>
          </div>

          {group.options.map((option) => {
            const stance = position.stances.find((s) => s.option === option.key)!;
            const rounded = Math.max(-2, Math.min(2, Math.round(stance.value)));
            // The avatar's own estimate (falls back to the shown value with an older server).
            const avatar = stance.inferred ?? stance.value;
            const open = openOption === option.key;
            return (
              <div key={option.key} id={`option-${option.key}`}
                className={`option${option.key === position.preferred ? " chosen" : ""}${option.key === position.current ? " current" : ""}${option.inferable ? "" : " historical"}`}>
                <div className="option-main">
                  <div className="option-head">
                    <button className="option-name" aria-expanded={open} onClick={() => setOpenOption(open ? null : option.key)}
                      title={t("positions.showDescription")}>
                      <strong>{option.name}</strong> <span className="muted">{open ? "▾" : "▸"}</span>
                    </button>
                    {option.key === position.preferred && <span className="tag chosen-tag">{t("positions.chosenShort")}</span>}
                    {option.key === position.current && <span className="tag current-tag">{t("positions.currentShort")}</span>}
                    {!option.inferable && <span className="tag" title={t("positions.explicitOnlyTitle")}>{t("positions.explicitOnly")}</span>}
                  </div>
                  <span className="muted small">
                    {meta.stanceLabels[String(rounded)]} · {t(`positions.source.${stance.source}`)} ·{" "}
                    <span className="stance-value" title={t("positions.avatarValueHelp")}>{t("positions.avatarValue", { value: signed(avatar) })}</span>
                  </span>
                </div>
                <div className="segmented stance-buttons" role="group" aria-label={t("positions.stanceGroup", { option: option.name })}>
                  {STANCES.map((v) => (
                    <button key={v} aria-pressed={stance.source === "you" && rounded === v}
                      data-default={stance.source !== "you" && rounded === v ? "" : undefined}
                      title={stance.source === "you" && rounded === v
                        ? t("positions.removeRating") : meta.stanceLabels[String(v)]}
                      onClick={() => setStance(option.key, v)}>
                      {v > 0 ? `+${v}` : v}
                    </button>
                  ))}
                </div>
                {open && (
                  <div className="option-description small">
                    {option.description && <p className="muted">{option.description}</p>}
                    <ul className="option-fit">
                      {Object.entries(option.position).map(([k, v]) => {
                        const gap = Math.abs(v - (position.scores[k] ?? 0));
                        return (
                          <li key={k} className={gap < 0.35 ? "near" : gap > 0.9 ? "far" : ""}>
                            {t("positions.fit", { slider: sliderName(k), option: fmt(v), yours: fmt(position.scores[k] ?? 0) })}
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}
              </div>
            );
          })}
        </section>
      </div>
    </div>
  );
}

// A labelled bar for how far a law has moved towards another option, or how
// fully it's applied in practice (like Victoria 3's law enactment).
function LawMeter({ label, value, help, source }: { label: string; value: number; help: string; source?: string }) {
  return (
    <div className="law-meter" title={help}>
      <div className="law-meter-head">
        <span className="small">{label}</span>
        <strong className="small">{Math.round(value * 100)}%</strong>
      </div>
      <div className="bar thin" role="img" aria-label={`${label}: ${Math.round(value * 100)}%`}>
        <div className="fill" style={{ width: `${value * 100}%` }} />
      </div>
      <span className="muted small">{help}{source && <> <a href={source} target="_blank" rel="noopener noreferrer">↗</a></>}</span>
    </div>
  );
}
