import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { LANGUAGES, setLanguage, type Language } from "./i18n";
import { api, getApiCountry, setApiCountry, type Meta, type Profile, type QuizMode, type RandomRespondent, type Results } from "./api";
import { Icon } from "./components/Icon";
import UiSettings, { applyUi, loadUi, type Ui } from "./components/UiSettings";
import Onboarding from "./components/Onboarding";
import Quiz from "./components/Quiz";
import ResultsView from "./components/ResultsView";
import LawEditor from "./components/LawEditor";
import Bills from "./components/Bills";
import HowItWorks from "./components/HowItWorks";

type View = "start" | "quiz" | "results" | "positions" | "bills" | "how";
type Theme = "system" | "light" | "dark";

const PROFILE_KEY = "political-avatar.profile";
const THEME_KEY = "political-avatar.theme";
const RESPONDENT_KEY = "political-avatar.random-respondent";

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* storage unavailable: the app still works, it just won't remember */
  }
}

// Icons shown with the tab names in the phone tab bar.
const TAB_ICONS: Record<string, string> = { start: "home", results: "chart", positions: "list", bills: "inbox", how: "help" };
const VIEWS: View[] = ["start", "quiz", "results", "positions", "bills", "how"];

function initialView(hasProfile: boolean): View {
  const fromHash = location.hash.slice(1) as View;
  if (VIEWS.includes(fromHash) && fromHash !== "quiz" && (hasProfile || ["start", "how"].includes(fromHash))) return fromHash;
  return hasProfile ? "results" : "start";
}

export default function App() {
  const { t, i18n } = useTranslation();
  const language = i18n.language as Language;
  // Topic to open on the Positions page (e.g. from an example in Your values).
  const [positionsGroup, setPositionsGroup] = useState<string | undefined>();
  const [country, setCountryState] = useState(getApiCountry);
  const setCountry = (next: string) => { setApiCountry(next); setCountryState(next); };
  const [meta, setMeta] = useState<Meta | null>(null);
  const [profile, setProfile] = useState<Profile | null>(() => load<Profile | null>(PROFILE_KEY, null));
  const [results, setResults] = useState<Results | null>(null);
  const [view, setViewState] = useState<View>(() => initialView(!!load<Profile | null>(PROFILE_KEY, null)));
  const [quizMode, setQuizMode] = useState<QuizMode>("core");
  const [theme, setTheme] = useState<Theme>(() => load<Theme>(THEME_KEY, "system"));
  const [ui, setUi] = useState<Ui>(loadUi);
  useEffect(() => applyUi(ui), [ui]);
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => applyUi(ui);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [ui]);
  const [error, setError] = useState<string | null>(null);
  // Hidden truth of the last "Random person", shown on the results page.
  const [respondent, setRespondent] = useState<RandomRespondent | null>(() => load<RandomRespondent | null>(RESPONDENT_KEY, null));

  // Content comes from the server in the chosen language, so refetch on change.
  useEffect(() => {
    api.meta().then(setMeta).catch((e) => setError(String(e)));
  }, [language, country]);

  // Keep the view in the URL hash so the back button and links work.
  const setView = useCallback((next: View) => {
    setViewState(next);
    if (location.hash !== `#${next}`) history.pushState(null, "", `#${next}`);
  }, []);
  useEffect(() => {
    const onPop = () => setViewState(initialView(true));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  useEffect(() => {
    if (theme === "system") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.setAttribute("data-theme", theme);
    applyUi(ui);  // the page colours depend on light/dark
    save(THEME_KEY, theme);
  }, [theme]);

  // Any profile change (quiz, ideology, position edits) recomputes the results server-side.
  useEffect(() => {
    if (!profile) return;
    save(PROFILE_KEY, profile);
    let cancelled = false;
    api.results(profile)
      .then((r) => { if (!cancelled) { setResults(r); setError(null); } })
      .catch((e) => !cancelled && setError(String(e)));
    return () => { cancelled = true; };
  }, [profile, language, country]);

  const startQuiz = (mode: QuizMode) => { setQuizMode(mode); setView("quiz"); };
  const finish = useCallback((p: Profile, who: RandomRespondent | null = null) => {
    setResults(null);
    setRespondent(who);
    save(RESPONDENT_KEY, who);
    setProfile(p);
    setView("results");
    window.scrollTo(0, 0);
  }, [setView]);
  const restart = () => { setProfile(null); setResults(null); setRespondent(null); save(RESPONDENT_KEY, null); setView("start"); };
  const fail = (e: unknown) => setError(String(e));
  const newRandom = () => api.random().then((r) => finish(r.profile, r.respondent)).catch(fail);

  const tabs: { key: View; label: string; needsProfile: boolean }[] = [
    { key: "start", label: t("app.tabs.start"), needsProfile: false },
    { key: "results", label: t("app.tabs.results"), needsProfile: true },
    { key: "positions", label: t("app.tabs.positions"), needsProfile: true },
    { key: "bills", label: t("app.tabs.bills"), needsProfile: true },
    { key: "how", label: t("app.tabs.how"), needsProfile: false },
  ];
  const nextTheme: Record<Theme, Theme> = { system: "light", light: "dark", dark: "system" };

  return (
    <>
      <a className="skip-link" href="#main"
        onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>{t("app.skip")}</a>
      <header className="app-header">
        <button className="brand" onClick={() => setView("start")} title={t("app.tabs.start")}>
          <Icon name="logo" /> {t("app.title")}
        </button>
        <nav aria-label="Main">
          {tabs.map((t) => (
            <button key={t.key} className="tab" aria-current={view === t.key ? "page" : undefined}
              disabled={t.needsProfile && !profile} onClick={() => setView(t.key)}>
              <span className="tab-icon" aria-hidden="true"><Icon name={TAB_ICONS[t.key]} /></span>
              <span className="tab-label">{t.label}</span>
            </button>
          ))}
        </nav>
        <div className="header-controls">
        {meta && (
          <select className="lang-select" value={country} aria-label={t("app.country")}
            onChange={(e) => setCountry(e.target.value)}>
            {Object.entries(meta.countries).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
          </select>
        )}
        <select className="lang-select" value={language} aria-label={t("app.language")}
          onChange={(e) => setLanguage(e.target.value as Language)}>
          {Object.entries(LANGUAGES).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
        </select>
        <UiSettings ui={ui} onChange={setUi} />
        <button className="icon-btn" onClick={() => setTheme(nextTheme[theme])}
          aria-label={t("app.theme", { theme: t(`app.themes.${theme}`), next: t(`app.themes.${nextTheme[theme]}`) })}
          title={t("app.theme", { theme: t(`app.themes.${theme}`), next: t(`app.themes.${nextTheme[theme]}`) })}>
          <Icon name={theme === "dark" ? "moon" : theme === "light" ? "sun" : "contrast"} />
        </button>
        </div>
      </header>
      <main id="main" tabIndex={-1}>
        {error && <p className="error" role="alert">{t("app.error", { error })}</p>}
        {!meta ? <p className="muted">{t("app.loading")}</p> : (
          <>
            {view === "start" && (
              <Onboarding meta={meta} hasProfile={!!profile} onQuiz={startQuiz}
                onIdeology={(name) => api.ideology(name).then((p) => finish(p)).catch(fail)}
                onRandom={newRandom}
                onContinue={() => setView("results")} onRestart={restart} />
            )}
            {view === "quiz" && <Quiz meta={meta} mode={quizMode} onDone={(p) => finish(p)} onCancel={() => setView("start")} />}
            {!["start", "quiz", "how"].includes(view) && profile && !results && !error && (
              <p className="muted" role="status">{t("app.building")}</p>
            )}
            {view === "results" && profile && results && (
              <ResultsView meta={meta} results={results} respondent={respondent}
                onEditPositions={(group?: string) => { setPositionsGroup(group); setView("positions"); }} onNewRandom={newRandom} />
            )}
            {view === "positions" && profile && results && (
              <LawEditor key={positionsGroup} meta={meta} profile={profile} results={results} onChange={setProfile} initialGroup={positionsGroup} />
            )}
            {view === "bills" && profile && results && <Bills meta={meta} profile={profile} results={results} onChange={setProfile} />}
            {view === "how" && <HowItWorks meta={meta} country={country} />}
          </>
        )}
      </main>
    </>
  );
}
