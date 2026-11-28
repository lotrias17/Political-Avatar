"""
Synthetic respondents: people with a known (hidden) position who answer the
quiz with noise. Used by the "Random person" button, the simulation, the
tests and scripts/evaluate_scoring.py to check that scoring recovers the
position.

A respondent agrees with a statement according to the same kind of response
curve as scoring.score_model, but with its own slope, Likert rounding, random
noise and a personal yes-saying bias (acquiescence), so the scoring model is
never handed answers that fit it exactly.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from axes import SUB_AXIS_KEYS
from ideologies import IDEOLOGIES, Ideology
from questions import LIKERT, Question

LIKERT_VALUES = sorted(v for _, v in LIKERT.values())


@dataclass
class Respondent:
    position: dict[str, float]      # true sub-axis scores in [-1, 1]
    slope: float = 1.5              # how sharply agreement changes with position
    noise: float = 0.35             # random variation in each answer
    acquiescence: float = 0.0       # tendency to agree regardless of content
    ideology: Ideology | None = None

    def expected(self, question: Question) -> float:
        main = question.main_axis
        total = sum(abs(w) for w in question.weights.values())
        z = sum(abs(w) * (math.copysign(1.0, w) * self.position[k]
                          - (question.extremity if k == main else 0.0))
                for k, w in question.weights.items()) / total
        return math.tanh(self.slope * z)

    def answer(self, question: Question, rng: random.Random) -> float:
        value = self.expected(question) + self.acquiescence + rng.gauss(0, self.noise)
        return min(LIKERT_VALUES, key=lambda v: abs(v - value))

    def answer_all(self, questions: list[Question], rng: random.Random) -> list[float]:
        return [self.answer(q, rng) for q in questions]


def uniform_respondent(rng: random.Random, **kwargs) -> Respondent:
    """Independent uniform position on every sub-axis: covers the whole range."""
    return Respondent({k: rng.uniform(-1, 1) for k in SUB_AXIS_KEYS}, **kwargs)


def ideology_respondent(rng: random.Random, spread: float = 0.2) -> Respondent:
    """A plausible person: a random ideology plus individual variation."""
    ideology = rng.choice(IDEOLOGIES)
    position = {k: max(-1.0, min(1.0, v + rng.gauss(0, spread)))
                for k, v in ideology.scores().items()}
    return Respondent(position, acquiescence=rng.gauss(0, 0.15), ideology=ideology)
