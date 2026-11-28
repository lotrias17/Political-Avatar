"""
How precise is the adaptive quiz? Synthetic people with known positions take
(a) the adaptive quiz, (b) the same number of statements picked at random,
(c) the full extended quiz. Prints the mean error per slider for each.

Usage:
    python scripts/evaluate_adaptive.py [respondents]
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adaptive import next_question, score_adaptive  # noqa: E402
from axes import SUB_AXIS_KEYS  # noqa: E402
from questions_extended import EXTENDED_QUESTIONS  # noqa: E402
from scoring import score  # noqa: E402
from simulate import uniform_respondent  # noqa: E402


def error(person, answers, scorer=None) -> float:
    estimate = (scorer or (lambda a: score(EXTENDED_QUESTIONS, a)))(answers)
    return sum(abs(estimate[k] - person.position[k]) for k in SUB_AXIS_KEYS) / len(SUB_AXIS_KEYS)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    rng = random.Random(5)
    totals = {"adaptive": 0.0, "random": 0.0, "full": 0.0}
    asked_counts = []
    for _ in range(n):
        person = uniform_respondent(rng, acquiescence=rng.gauss(0, 0.15))
        full = person.answer_all(EXTENDED_QUESTIONS, rng)
        # The person answers the same way whichever order statements come in.
        adaptive, asked = [None] * len(full), set()
        while (i := next_question(adaptive, asked)) is not None:
            asked.add(i)
            adaptive[i] = full[i]
        picked = rng.sample(range(len(full)), len(asked))
        sample = [full[i] if i in picked else None for i in range(len(full))]
        totals["adaptive"] += error(person, adaptive, score_adaptive)
        totals["random"] += error(person, sample)
        totals["full"] += error(person, full)
        asked_counts.append(len(asked))
    asked = sum(asked_counts) / n
    print(f"{n} synthetic respondents; the adaptive quiz asked {asked:.0f} statements on average")
    print(f"  adaptive ({asked:.0f})        mean error {totals['adaptive'] / n:.3f}")
    print(f"  random ({asked:.0f})          mean error {totals['random'] / n:.3f}")
    print(f"  full ({len(EXTENDED_QUESTIONS)})           mean error {totals['full'] / n:.3f}")


if __name__ == "__main__":
    main()
