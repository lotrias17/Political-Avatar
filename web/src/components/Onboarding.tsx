import type React from "react";
import { useRef, useState } from "react";
import More from "./More";
import { Trans, useTranslation } from "react-i18next";
import type { Meta, QuizMode } from "../api";

interface Props {
  meta: Meta;
  hasProfile: boolean;
  onQuiz: (mode: QuizMode) => void;
  onIdeology: (name: string) => void;
  onRandom: () => void;
  onContinue: () => void;
  onRestart: () => void;
}

export default function Onboarding({ meta, hasProfile, onQuiz, onIdeology, onRandom, onContinue, onRestart }: Props) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState<string | null>(null);
  const picker = useRef<HTMLDivElement>(null);

  const choose = (name: string) => { setBusy(name); onIdeology(name); };

  return (
    <div className="stack start-screen">
      <section>
        <h1>{t("start.title")}</h1>
        <p className="muted page-intro" style={{ marginBottom: "0.25rem" }}>{t("start.introShort")}</p>
        <More>{t("start.intro", { country: meta.country })}</More>
        {hasProfile && (
          <div className="notice" style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
            <span>{t("start.existing")}</span>
            <button className="btn btn-primary" onClick={onContinue}>{t("start.seeResults")}</button>
            <button className="btn" onClick={onRestart}>{t("start.startOver")}</button>
          </div>
        )}
      </section>

      <section className="grid grid-2 start-options" aria-label={t("start.howToStart")}>
        <div className="choice-card quiz-card open">
          <div className="choice-head">
            <strong>{t("start.quiz.title")}</strong>
            <span>{t("start.quiz.text")}</span>
          </div>
          {(
            <div className="quiz-modes">
              {([
                ["core", meta.questionSets.core],
                ["adaptive", meta.adaptiveLength],
                ["extended", meta.questionSets.extended],
              ] as [QuizMode, number][]).map(([mode, count]) => (
                <button key={mode} className="mode" onClick={() => onQuiz(mode)}>
                  <span className="mode-title">{t(`start.modes.${mode}.title`)}</span>
                  <span className="muted small">{t(`start.modes.${mode}.meta`, { count })}</span>
                </button>
              ))}
              <p className="small muted finish-note">{t("start.finishAnytime")}<br />{t("start.morePrecise")}</p>
            </div>
          )}
        </div>
        <div className="choice-card ideology-card" ref={picker} aria-labelledby="ideology-heading">
          <strong id="ideology-heading">{t("start.ideology.title")}</strong>
          <span>{t("start.ideology.text")}</span>
          <div className="ideology-picker" role="group" aria-label={t("start.picker.families")}>
            {meta.families.map((f) => (
              <div key={f} className="ideology-family" style={{ "--family": meta.familyColors[f] ?? "#78909c" } as React.CSSProperties}>
                <span className="family-name">{f}</span>
                <div className="chip-list">
                  {meta.ideologies.filter((i) => i.family === f).map((i) => (
                    <button key={i.key} className="chip chip-small" onClick={() => choose(i.key)} disabled={busy !== null}
                      aria-busy={busy === i.key}>
                      {busy === i.key ? `${i.name}…` : i.name}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="card credit">
        <h2>{t("start.credit.title")}</h2>
        <p className="muted">{t("start.credit.short")}<br />
          <a href="https://augmenteddemocracy.com/" target="_blank" rel="noopener noreferrer">{t("start.credit.link")}</a>
        </p>
        <More><Trans i18nKey="start.credit.text" components={{ b: <strong /> }} /></More>
      </section>
      <p className="small muted dev-link">
        <button className="link-btn" onClick={() => { setBusy("random"); onRandom(); }} disabled={busy !== null}>
          {busy === "random" ? t("start.random.busy") : t("start.random.link")}
        </button>
      </p>

    </div>
  );
}
