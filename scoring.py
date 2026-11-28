"""
Turning quiz answers into sub-axis scores.

Two methods, kept side by side so scripts/evaluate_scoring.py can compare them:

- score_mean: balanced-keying average. For each sub-axis, average the
  agreement with statements pushing towards +1 and (negated) towards -1
  separately, then average the two. Simple, but it ignores how extreme each
  statement is, so a moderate who agrees with the mild statements of their
  side and rejects the extreme ones scores close to 0, and adding questions
  doesn't fix that.

- score_model: model-based. Each statement is assumed to be agreed with
  according to

      expected answer = tanh(SLOPE * (direction * position - extremity))

  so a mild statement (extremity < 0) is agreed with even by people slightly
  on the other side, and an extreme one (extremity > 0) only by committed
  supporters. The score is the position in [-1, 1] that best explains the
  answers (weighted least squares). With statements at several extremity
  levels, where agreement stops pins the position down, and more questions
  give a more precise answer. Both directions get equal total weight, so
  agreeing with everything still cancels out.

- score: what the quiz uses. Per sub-axis, the model when the answered
  statements cover at least MIN_LEVELS_FOR_MODEL extremity levels (the
  extended quiz), the mean otherwise (the core quiz, whose statements are all
  moderate, so the model has nothing to locate a threshold with and does
  worse). See scripts/evaluate_scoring.py for the numbers behind this.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from axes import SUB_AXIS_KEYS
from questions import Question

# Steepness of the response curve. Matches the synthetic respondents in
# simulate.py; with real answer data, fit it with scripts/fit_irt.py.
SLOPE = 1.5
MIN_LEVELS_FOR_MODEL = 3

# Fitted values from scripts/fit_irt.py, when calibration.json exists:
# a slope and per-statement extremities replacing the hand-set ones.
CALIBRATION_FILE = Path(__file__).resolve().parent / "calibration.json"
EXTREMITY: dict[str, float] = {}
if CALIBRATION_FILE.exists():
    _calibration = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))
    SLOPE = _calibration["slope"]
    EXTREMITY = _calibration["extremity"]


def _terms(questions: list[Question], answers: list[float | None]):
    """Per sub-axis: (answer, direction, extremity, weight), balanced per extremity level and direction."""
    raw: dict[str, list[tuple[float, float, float, float]]] = {k: [] for k in SUB_AXIS_KEYS}
    for question, answer in zip(questions, answers):
        if answer is None:
            continue
        main = question.main_axis
        for key, w in question.weights.items():
            extremity = EXTREMITY.get(question.text, question.extremity) if key == main else 0.0
            raw[key].append((answer, math.copysign(1.0, w), extremity, abs(w)))
    terms = {}
    for key, items in raw.items():
        # First balance each extremity level that both directions have, so
        # the two sides have the same mix of mild and extreme statements (an
        # extra mild statement on one side would otherwise pull the model's
        # fit of random answers towards that side). Then give both directions
        # the same total weight.
        level = {}
        for _, d, e, w in items:
            level[(d, e)] = level.get((d, e), 0.0) + w
        items = [(a, d, e, w * min(level[(d, e)], level[(-d, e)]) / level[(d, e)]
                  if (-d, e) in level else w) for a, d, e, w in items]
        totals = {s: sum(w for _, d, _, w in items if d == s) for s in (1.0, -1.0)}
        sides = sum(1 for t in totals.values() if t)
        terms[key] = [(a, d, e, w / (totals[d] * sides)) for a, d, e, w in items]
    return terms


def score_mean(questions: list[Question], answers: list[float | None]) -> dict[str, float]:
    scores = {}
    for key, items in _terms(questions, answers).items():
        # Weights are already balanced per direction, so the weighted mean of
        # direction * answer is the average of the two directions' means.
        scores[key] = round(sum(w * d * a for a, d, _, w in items), 3) if items else 0.0
    return scores


def _sse(items, theta: float) -> float:
    return sum(w * (a - math.tanh(SLOPE * (d * theta - e))) ** 2 for a, d, e, w in items)


def _fit(items) -> float:
    # Coarse grid, then refine around the best point.
    best = min((i / 20 for i in range(-20, 21)), key=lambda t: _sse(items, t))
    fine = [best + j / 400 for j in range(-20, 21) if -1 <= best + j / 400 <= 1]
    return round(min(fine, key=lambda t: _sse(items, t)), 3)


def score_model(questions: list[Question], answers: list[float | None]) -> dict[str, float]:
    return {key: _fit(items) if items else 0.0
            for key, items in _terms(questions, answers).items()}


def score(questions: list[Question], answers: list[float | None]) -> dict[str, float]:
    scores = {}
    for key, items in _terms(questions, answers).items():
        if not items:
            scores[key] = 0.0
        elif len({e for _, _, e, _ in items}) >= MIN_LEVELS_FOR_MODEL:
            scores[key] = _fit(items)
        else:
            scores[key] = round(sum(w * d * a for a, d, _, w in items), 3)
    return scores
