"""
Does answering more questions pin a person's position down?

Simulates respondents with known positions answering question banks of
increasing size, scores them with both methods in scoring.py, and reports:

  error   RMS distance between estimated and true sub-axis scores (lower = better)
  scale   slope of estimate vs truth (1 = right scale, < 1 = squeezed towards 0)
  retest  RMS difference between two independent sittings of the same person
          (lower = more stable)

for several respondent response slopes, since real people's slope is unknown.

Usage:
    python scripts/evaluate_scoring.py [respondents]
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from axes import SUB_AXIS_KEYS  # noqa: E402
from questions import QUESTIONS  # noqa: E402
from questions_extended import EXTENDED_QUESTIONS  # noqa: E402
from scoring import score, score_mean, score_model  # noqa: E402
from simulate import uniform_respondent  # noqa: E402


def balanced_subset(size: int, rng: random.Random):
    """Core questions plus a random sample of the extra ones."""
    extra = EXTENDED_QUESTIONS[len(QUESTIONS):]
    return QUESTIONS + rng.sample(extra, size - len(QUESTIONS))


def evaluate(bank, method, slope: float, n: int, seed: int) -> tuple[float, float, float]:
    rng = random.Random(seed)
    sq_err, retest, xs, ys = 0.0, 0.0, [], []
    for _ in range(n):
        person = uniform_respondent(rng, slope=slope, acquiescence=rng.gauss(0, 0.2))
        first = method(bank, person.answer_all(bank, rng))
        second = method(bank, person.answer_all(bank, rng))
        for k in SUB_AXIS_KEYS:
            sq_err += (first[k] - person.position[k]) ** 2
            retest += (first[k] - second[k]) ** 2
            xs.append(person.position[k])
            ys.append(first[k])
    count = n * len(SUB_AXIS_KEYS)
    mx, my = sum(xs) / count, sum(ys) / count
    scale = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return math.sqrt(sq_err / count), scale, math.sqrt(retest / count)


METHODS = {"mean": score_mean, "model": score_model, "quiz (hybrid)": score}


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    rng = random.Random(0)
    banks = [("core 46", QUESTIONS)] + [(f"{s} questions", balanced_subset(s, rng)) for s in (100, 200)]
    banks.append((f"extended {len(EXTENDED_QUESTIONS)}", EXTENDED_QUESTIONS))
    for slope in (1.0, 1.5, 2.5):
        print(f"\nRespondent slope {slope}")
        print(f"  {'':16}" + "".join(f"{name:^26}" for name in METHODS))
        print(f"  {'bank':16}" + "   error  scale  retest   " * len(METHODS))
        for label, bank in banks:
            row = [evaluate(bank, fn, slope, n, seed=1) for fn in METHODS.values()]
            print(f"  {label:16}" + "".join(f"   {r[0]:.3f}  {r[1]:5.2f}  {r[2]:.3f}   " for r in row))


if __name__ == "__main__":
    main()
