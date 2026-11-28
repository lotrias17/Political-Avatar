"""
Adaptive quiz: ask the statements that tell the most about the user, and
score the answers with a full probability distribution per slider.

For every slider the avatar keeps a posterior over positions (a grid from -1
to +1, uniform prior), updated with each answer under the scoring model

    answer = tanh(SLOPE * (direction * position - extremity)) + noise.

After each answer the next statement is chosen by:
1. slider: the one whose posterior is widest (largest variance), so effort
   goes where the avatar is least sure, not equally to every slider;
2. direction: if one side (towards -1 or +1) already has two more answers on
   that slider than the other, the other side, so the keying stays balanced;
3. statement: the one with the most expected information over the current
   posterior (the model's slope is steepest where the statement's extremity
   meets the user's likely position).

The quiz stops after ADAPTIVE_LENGTH statements. Scoring (score_adaptive)
first removes the user's yes-saying tendency (their mean answer: the bank is
balanced, so content cancels out), then takes each slider's posterior mean.

scripts/evaluate_adaptive.py (40 simulated respondents), mean slider error:
126 statements 0.088 (105: 0.104, 147: 0.083), against the earlier fixed
design (7 per slider, point estimate) 0.092 with 147 and 0.115 with 105, as
many random statements 0.13-0.18, and the full 516-statement quiz 0.069.
"""

from __future__ import annotations

import math

import scoring
from axes import SUB_AXIS_KEYS
from questions_extended import EXTENDED_QUESTIONS

ADAPTIVE_LENGTH = 126
GRID = [i / 20 for i in range(-20, 21)]
# Assumed answer noise: wider when choosing statements (robust), narrower when
# scoring (sharper estimates); both tuned on simulated respondents.
SELECT_NOISE = 0.5
SCORE_NOISE = 0.35

_MAIN = [q.main_axis for q in EXTENDED_QUESTIONS]
_SIGN = [math.copysign(1.0, q.weights[q.main_axis]) for q in EXTENDED_QUESTIONS]


def _posterior(answers: list[float | None], key: str, noise: float) -> list[float]:
    logp = [0.0] * len(GRID)
    for j, a in enumerate(answers):
        if a is None or _MAIN[j] != key:
            continue
        e = EXTENDED_QUESTIONS[j].extremity
        for g, t in enumerate(GRID):
            logp[g] -= (a - math.tanh(scoring.SLOPE * (_SIGN[j] * t - e))) ** 2 / (2 * noise * noise)
    top = max(logp)
    weights = [math.exp(x - top) for x in logp]
    total = sum(weights)
    return [w / total for w in weights]


def _mean_variance(posterior: list[float]) -> tuple[float, float]:
    mean = sum(p * t for p, t in zip(posterior, GRID))
    return mean, sum(p * (t - mean) ** 2 for p, t in zip(posterior, GRID))


def next_question(answers: list[float | None], asked: set[int]) -> int | None:
    """
    Index (in EXTENDED_QUESTIONS) of the statement to ask next, or None when
    done. `answers` is in canonical order (None = not answered or skipped);
    `asked` holds every index already shown, skipped ones included.
    """
    if len(asked) >= ADAPTIVE_LENGTH:
        return None
    available = {k: [j for j in range(len(EXTENDED_QUESTIONS)) if j not in asked and _MAIN[j] == k]
                 for k in SUB_AXIS_KEYS}
    open_axes = [k for k in SUB_AXIS_KEYS if available[k]]
    if not open_axes:
        return None
    posteriors = {k: _posterior(answers, k, SELECT_NOISE) for k in open_axes}
    axis = max(open_axes, key=lambda k: _mean_variance(posteriors[k])[1])

    plus = sum(1 for j in asked if _MAIN[j] == axis and _SIGN[j] > 0)
    minus = sum(1 for j in asked if _MAIN[j] == axis and _SIGN[j] < 0)
    pool = available[axis]
    if abs(plus - minus) >= 2:
        wanted = 1.0 if plus < minus else -1.0
        pool = [j for j in pool if _SIGN[j] == wanted] or pool

    def information(j: int) -> float:
        e = EXTENDED_QUESTIONS[j].extremity
        return sum(p * (1 - math.tanh(scoring.SLOPE * (_SIGN[j] * t - e)) ** 2) ** 2
                   for p, t in zip(posteriors[axis], GRID))

    return max(pool, key=lambda j: (information(j), -j))


def score_adaptive(answers: list[float | None]) -> dict[str, float]:
    """Posterior mean per slider, after removing the user's yes-saying tendency."""
    given = [a for a in answers if a is not None]
    bias = sum(given) / len(given) if given else 0.0
    corrected = [None if a is None else max(-1.0, min(1.0, a - bias)) for a in answers]
    return {k: round(_mean_variance(_posterior(corrected, k, SCORE_NOISE))[0], 3) for k in SUB_AXIS_KEYS}
