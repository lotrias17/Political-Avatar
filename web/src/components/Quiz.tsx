import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type Answer, type Meta, type Profile, type QuestionSet, type QuizMode } from "../api";
import { Icon } from "./Icon";

interface Props {
  meta: Meta;
  mode: QuizMode;
  onDone: (profile: Profile) => void;
  onCancel: () => void;
}

function shuffled<T>(items: T[]): T[] {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

export default function Quiz({ meta, mode, onDone, onCancel }: Props) {
  const { t, i18n } = useTranslation();
  const set: QuestionSet = mode === "core" ? "core" : "extended";
  const adaptive = mode === "adaptive";
  const [texts, setTexts] = useState<Record<number, string> | null>(null);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [order, setOrder] = useState<number[]>([]);  // statement ids in the order shown
  const [step, setStep] = useState(0);
  const [adaptiveTotal, setAdaptiveTotal] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  // A new quiz: shuffle the statements (shown in random order, stored in
  // canonical order), or ask the server for the first adaptive one.
  useEffect(() => {
    api.questions(set).then((qs) => {
      const empty = new Array(qs.length).fill(null);
      setAnswers(empty);
      setStep(0);
      if (adaptive) {
        api.next(empty, []).then((r) => { setOrder(r.next === null ? [] : [r.next]); setAdaptiveTotal(r.total); });
      } else {
        setOrder(shuffled(qs.map((q) => q.id)));
      }
    });
  }, [mode]);
  // A language change only swaps the texts.
  useEffect(() => {
    api.questions(set).then((qs) => setTexts(Object.fromEntries(qs.map((q) => [q.id, q.text]))));
  }, [set, i18n.language]);

  const total = adaptive ? adaptiveTotal : order.length;
  const currentId = order[step];
  const current = texts && currentId !== undefined ? { id: currentId, text: texts[currentId] } : undefined;
  const answered = useMemo(() => answers.filter((a) => a !== null).length, [answers]);

  const submit = (final: Answer[]) => {
    setSubmitting(true);
    // Adaptive answers are extended statements, scored per slider by adaptive.py.
    api.score(adaptive ? "adaptive" : set, final).then(onDone).finally(() => setSubmitting(false));
  };

  const answer = (value: Answer) => {
    if (!current) return;
    // Choosing the answer already given clears it and stays on this statement.
    if (value !== null && answers[current.id] === value) {
      const cleared = [...answers];
      cleared[current.id] = null;
      setAnswers(cleared);
      return;
    }
    const next = [...answers];
    next[current.id] = value;
    setAnswers(next);
    if (step + 1 < order.length) setStep(step + 1);
    else if (adaptive) {
      setSubmitting(true);
      api.next(next, order).then((r) => {
        setSubmitting(false);
        if (r.next === null) submit(next);
        else { setOrder([...order, r.next]); setStep(step + 1); }
      });
    } else submit(next);
  };

  // Leaving loses the answers, so it asks first.
  const [confirmExit, setConfirmExit] = useState(false);
  const exit = () => (answered > 0 ? setConfirmExit(true) : onCancel());

  // Keyboard: 1-5 answer, S skips, B / Backspace / ← previous, F finishes, Esc exits (asks first).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement || submitting) return;
      if (confirmExit) {
        if (e.key === "Escape") setConfirmExit(false);
        return;
      }
      const key = e.key.toLowerCase();
      const n = Number(e.key);
      if (n >= 1 && n <= meta.likert.length) answer(meta.likert[n - 1].value);
      else if (key === "s") answer(null);
      else if ((key === "backspace" || key === "arrowleft" || key === "b") && step > 0) setStep(step - 1);
      else if (key === "f" && answered > 0) submit(answers);
      else if (key === "escape") exit();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!current) return <p className="muted">{t("quiz.loading")}</p>;
  const chosen = answers[current.id];

  return (
    <div className="quiz stack">
      <div className="card-header">
        <button className="btn" onClick={exit}>
          <Icon name="back" size={16} /> {t("quiz.exit")} <kbd className="muted">Esc</kbd>
        </button>
        <span className="muted" aria-live="polite">{t("quiz.progress", { current: step + 1, total })}</span>
      </div>
      <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={step}
        aria-label={t("quiz.progressLabel")}><div style={{ width: `${(step / total) * 100}%` }} /></div>

      <section className="card stack">
        <p className="statement">{current.text}</p>
        <div className="likert" role="group" aria-label={t("quiz.agreeGroup")}>
          {meta.likert.map((l, i) => (
            <button key={l.label} aria-pressed={chosen === l.value} onClick={() => answer(l.value)} disabled={submitting}
              data-tone={l.value < 0 ? (l.value <= -1 ? "strong-no" : "no") : l.value > 0 ? (l.value >= 1 ? "strong-yes" : "yes") : "neutral"}>
              {l.label}<kbd>{i + 1}</kbd>
            </button>
          ))}
        </div>
        <div className="quiz-actions">
          <div>
            <button className="btn" onClick={() => setStep(step - 1)} disabled={step === 0 || submitting}>
              {t("quiz.previous")} <kbd className="muted">B</kbd>
            </button>
            <button className="btn" onClick={() => answer(null)} disabled={submitting}>{t("quiz.skip")} <kbd className="muted">S</kbd></button>
          </div>
          <button className="btn btn-primary" onClick={() => submit(answers)} disabled={submitting || answered === 0}>
            {submitting ? t("quiz.scoring") : t("quiz.finish", { count: answered })} <kbd>F</kbd>
          </button>
        </div>
      </section>
      <p className="muted small">{t("quiz.finishAnytime")}</p>
      {confirmExit && (
        <div className="modal-backdrop" onClick={() => setConfirmExit(false)}>
          <div className="modal card confirm" role="alertdialog" aria-modal="true" aria-labelledby="exit-title"
            onClick={(e) => e.stopPropagation()}>
            <h2 id="exit-title">{t("quiz.exitTitle")}</h2>
            <p>{t("quiz.exitText", { count: answered })}</p>
            <div className="confirm-actions">
              <button className="btn" onClick={() => setConfirmExit(false)} autoFocus>{t("quiz.keepGoing")}</button>
              <button className="btn" onClick={() => submit(answers)}>{t("quiz.finishInstead")}</button>
              <button className="btn btn-danger" onClick={onCancel}>{t("quiz.exitConfirm")}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
