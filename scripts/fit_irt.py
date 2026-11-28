"""
Fit the scoring model to real answers (item response theory, joint estimation).

The extended quiz scores each slider with

    expected answer = tanh(SLOPE * (direction * position - extremity))

where SLOPE and every statement's extremity are hand-set. Given enough real
respondents (a few hundred), both can be estimated from the answers by
alternating three steps until they settle:

1. each respondent's position on each slider, given the statements;
2. each statement's extremity, given everyone's positions;
3. the common slope, given both.

Positions and extremities can shift together without changing any prediction,
so after step 2 each slider is re-centred: the mean extremity of its
statements pushing each way is made equal (the hand-set bank is symmetric by
construction). Only a statement's main slider is used.

Usage:
    python scripts/fit_irt.py answers.json [--out calibration.json]
        answers.json: {"question_set": "extended", "answers": [[...], ...]},
        one list per respondent in canonical statement order, values in
        -1, -0.5, 0, 0.5, 1 or null (skipped).
    python scripts/fit_irt.py --simulate 300 [--true-slope 1.0]
        Validation: synthetic respondents answer with a known slope and
        perturbed extremities; prints how well both are recovered.

The output file has {"slope": s, "extremity": {statement text: e}}; copy it to
calibration.json in the project root and scoring.py uses it.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scoring  # noqa: E402
from axes import SUB_AXIS_KEYS  # noqa: E402
from questions import QUESTIONS  # noqa: E402
from questions_extended import EXTENDED_QUESTIONS  # noqa: E402
from simulate import uniform_respondent  # noqa: E402

SETS = {"core": QUESTIONS, "extended": EXTENDED_QUESTIONS}
GRID = [i / 20 for i in range(-20, 21)]
SLOPES = [0.5 + i / 10 for i in range(31)]  # 0.5 .. 3.5


def sse(pairs, slope: float) -> float:
    """pairs: (answer, direction, position, extremity)."""
    return sum((a - math.tanh(slope * (d * t - e))) ** 2 for a, d, t, e in pairs)


def best(values, cost):
    coarse = min(values, key=cost)
    step = (values[1] - values[0]) / 10
    return min((coarse + j * step for j in range(-10, 11)), key=cost)


def fit(questions, answers, slope: float, extremity: list[float], rounds: int = 6, log=print):
    main = [q.main_axis for q in questions]
    sign = [math.copysign(1.0, q.weights[q.main_axis]) for q in questions]
    by_axis = {k: [j for j, m in enumerate(main) if m == k] for k in SUB_AXIS_KEYS}
    theta = [{k: 0.0 for k in SUB_AXIS_KEYS} for _ in answers]
    for r in range(rounds):
        # 1. Positions.
        for i, row in enumerate(answers):
            for k, items in by_axis.items():
                obs = [(row[j], sign[j], extremity[j]) for j in items if row[j] is not None]
                if obs:
                    theta[i][k] = max(-1.0, min(1.0, best(GRID, lambda t: sum(
                        (a - math.tanh(slope * (d * t - e))) ** 2 for a, d, e in obs))))
        # 2. Extremities.
        for j in range(len(questions)):
            obs = [(row[j], sign[j], theta[i][main[j]]) for i, row in enumerate(answers) if row[j] is not None]
            if obs:
                extremity[j] = best(GRID, lambda e: sum((a - math.tanh(slope * (d * t - e))) ** 2 for a, d, t in obs))
        # Re-centre each slider: equal mean extremity in both directions.
        for k, items in by_axis.items():
            plus = [extremity[j] for j in items if sign[j] > 0]
            minus = [extremity[j] for j in items if sign[j] < 0]
            if plus and minus:
                c = (sum(plus) / len(plus) - sum(minus) / len(minus)) / 2
                for j in items:
                    extremity[j] -= c * sign[j]
                for th in theta:
                    th[k] -= c
        # 3. Slope.
        pairs = [(row[j], sign[j], theta[i][main[j]], extremity[j])
                 for i, row in enumerate(answers) for j in range(len(questions)) if row[j] is not None]
        slope = best(SLOPES, lambda s: sse(pairs, s))
        log(f"  round {r + 1}: slope {slope:.2f}, mean squared error {sse(pairs, slope) / len(pairs):.4f}")
    return slope, extremity


def simulate(n: int, true_slope: float, seed: int = 7, truth: list[float] | None = None):
    """Synthetic answers; returns the people (validation) or the statements (fitting)."""
    rng = random.Random(seed)
    questions = EXTENDED_QUESTIONS
    # The truth differs from the hand-set bank: every extremity is off by up to ±0.3.
    true_ext = truth or [max(-1.0, min(1.0, q.extremity + rng.uniform(-0.3, 0.3))) for q in questions]
    shifted = [replace(q, extremity=e) for q, e in zip(questions, true_ext)]
    people, answers = [], []
    for _ in range(n):
        person = uniform_respondent(rng, slope=true_slope, acquiescence=rng.gauss(0, 0.15))
        people.append(person)
        answers.append(person.answer_all(shifted, rng))
    return (people if truth else questions), answers, true_ext


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("answers", nargs="?", help="JSON file with real answers")
    parser.add_argument("--out", default="calibration.json")
    parser.add_argument("--simulate", type=int, metavar="N", help="validate on N synthetic respondents")
    parser.add_argument("--true-slope", type=float, default=1.0)
    args = parser.parse_args()

    if args.simulate:
        questions, answers, truth = simulate(args.simulate, args.true_slope)
        start = [q.extremity for q in questions]
        before = sum(abs(a - b) for a, b in zip(start, truth)) / len(truth)
        print(f"{args.simulate} synthetic respondents, true slope {args.true_slope}, "
              f"hand-set extremities off by {before:.3f} on average")
        slope, ext = fit(questions, answers, 1.5, list(start))
        after = sum(abs(a - b) for a, b in zip(ext, truth)) / len(truth)
        print(f"Fitted slope {slope:.2f} (true {args.true_slope}); "
              f"extremity error {before:.3f} -> {after:.3f}")
        # What matters: do fresh respondents get placed better?
        fresh, fresh_answers, _ = simulate(200, args.true_slope, seed=99, truth=truth)
        for label, s, e in (("hand-set", scoring.SLOPE, {}),
                            ("fitted", slope, {q.text: x for q, x in zip(questions, ext)})):
            scoring.SLOPE, scoring.EXTREMITY = s, e
            errors = [abs(scoring.score(questions, row)[k] - person.position[k])
                      for person, row in zip(fresh, fresh_answers) for k in SUB_AXIS_KEYS]
            print(f"  scoring 200 new respondents with {label} values: mean error {sum(errors) / len(errors):.3f}")
        return
    if not args.answers:
        parser.error("give an answers file or --simulate N")
    data = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    questions = SETS[data.get("question_set", "extended")]
    answers = [row for row in data["answers"] if len(row) == len(questions)]
    print(f"{len(answers)} respondents, {len(questions)} statements")
    slope, ext = fit(questions, answers, 1.5, [q.extremity for q in questions])
    Path(args.out).write_text(json.dumps(
        {"slope": round(slope, 3), "extremity": {q.text: round(e, 3) for q, e in zip(questions, ext)}},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}: slope {slope:.2f}")


if __name__ == "__main__":
    main()
