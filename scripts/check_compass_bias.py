"""
Is the quiz biased towards some part of the compass?

Two checks, for the quick and the extended quiz:

1. Random answers: every respondent picks each Likert answer with equal
   probability. Answers carry no opinion, so an unbiased quiz should put them
   symmetrically around the centre: mean compass position ~ (0, 0) and the
   four quadrants equally full. Tested with a z-test on each mean and a
   chi-square test on the quadrant counts (df = 3, 5% critical value 7.81).
2. Synthetic people with a known position, spread uniformly on every slider,
   answering with noise and a personal yes-saying bias. An unbiased scorer
   gives a mean error (estimate - truth) of ~0 on every axis.

Random answers cluster near the centre whatever the questions (averaging many
answers), so an empty outer ring is expected; what matters is symmetry.

Usage:
    python scripts/check_compass_bias.py [respondents_quick] [respondents_extended]
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from avatar import PoliticalProfile  # noqa: E402
from axes import AXIS_KEYS  # noqa: E402
from questions import LIKERT, QUESTIONS  # noqa: E402
from questions_extended import EXTENDED_QUESTIONS  # noqa: E402
from scoring import score  # noqa: E402
from simulate import uniform_respondent  # noqa: E402

VALUES = [v for _, v in LIKERT.values()]
CHI2_CRITICAL_DF3 = 7.815


def mean_se(xs: list[float]) -> tuple[float, float]:
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m, math.sqrt(var / len(xs))


def report_means(label: str, xs: list[float]) -> bool:
    m, se = mean_se(xs)
    z = m / se if se else 0.0
    flag = "  <-- significant" if abs(z) > 1.96 else ""
    print(f"    {label:<14} mean {m:+.4f} ± {1.96 * se:.4f} (z = {z:+.2f}){flag}")
    return abs(z) > 1.96


def random_answers(questions, n: int, rng: random.Random) -> None:
    xs, ys, broad = [], [], {k: [] for k in AXIS_KEYS}
    quadrants = [0, 0, 0, 0]  # auth-left, auth-right, lib-left, lib-right
    for _ in range(n):
        profile = PoliticalProfile(scores=score(questions, [rng.choice(VALUES) for _ in questions]))
        x, y = profile.compass_position()
        xs.append(x)
        ys.append(y)
        for k, v in profile.broad_scores().items():
            broad[k].append(v)
        quadrants[(0 if y > 0 else 2) + (0 if x < 0 else 1)] += 1
    expected = n / 4
    chi2 = sum((q - expected) ** 2 / expected for q in quadrants)
    print(f"  Random answers, {n} respondents")
    report_means("compass x", xs)
    report_means("compass y", ys)
    for k in AXIS_KEYS:
        report_means(k, broad[k])
    shares = ", ".join(f"{name} {q / n:.1%}" for name, q in
                       zip(("auth-left", "auth-right", "lib-left", "lib-right"), quadrants))
    verdict = "significant" if chi2 > CHI2_CRITICAL_DF3 else "not significant"
    print(f"    quadrants: {shares}; chi-square {chi2:.2f} ({verdict} at 5%)")
    spread = sorted(math.hypot(x, y) for x, y in zip(xs, ys))
    print(f"    distance from centre: median {spread[n // 2]:.2f}, 95th percentile {spread[int(n * 0.95)]:.2f}")


def synthetic_people(questions, n: int, rng: random.Random) -> None:
    errors = {k: [] for k in AXIS_KEYS}
    for _ in range(n):
        person = uniform_respondent(rng, acquiescence=rng.gauss(0, 0.2))
        estimate = PoliticalProfile(scores=score(questions, person.answer_all(questions, rng))).broad_scores()
        truth = PoliticalProfile(scores=person.position).broad_scores()
        for k in AXIS_KEYS:
            errors[k].append(estimate[k] - truth[k])
    print(f"  Synthetic people with known positions, {n} respondents (estimate - truth)")
    for k in AXIS_KEYS:
        report_means(k, errors[k])


def main() -> None:
    n_quick = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    n_extended = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    rng = random.Random(12)
    for label, questions, n in (("Quick quiz", QUESTIONS, n_quick),
                                ("Extended quiz", EXTENDED_QUESTIONS, n_extended)):
        print(f"\n{label} ({len(questions)} statements)")
        random_answers(questions, n, rng)
        synthetic_people(questions, max(300, n // 10), rng)


if __name__ == "__main__":
    main()
