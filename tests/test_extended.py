"""The extended quiz and the scoring model: do more questions pin a position down?"""

import random

from avatar import score_answers
from axes import SUB_AXIS_KEYS
from questions import QUESTIONS
from questions_extended import EXTENDED_QUESTIONS, EXTRA, EXTREME, MILD, MODERATE, STRONG
from scoring import score, score_mean
from simulate import ideology_respondent, uniform_respondent


def test_extended_bank_has_every_level_in_both_directions():
    for key in SUB_AXIS_KEYS:
        for sign in (1, -1):
            levels = {q.extremity for q in EXTRA
                      if q.main_axis == key and sign * q.weights[key] > 0}
            assert levels == {MILD, MODERATE, STRONG, EXTREME}, (key, sign)


def test_acquiescence_cancels_on_extended_quiz():
    for value in (1.0, -1.0):
        scores = score_answers([value] * len(EXTENDED_QUESTIONS), EXTENDED_QUESTIONS).scores
        assert all(abs(v) < 0.05 for v in scores.values()), scores


def test_core_quiz_keeps_mean_scoring():
    rng = random.Random(0)
    answers = uniform_respondent(rng).answer_all(QUESTIONS, rng)
    assert score(QUESTIONS, answers) == score_mean(QUESTIONS, answers)


def mean_error(questions, n=20, seed=0):
    rng = random.Random(seed)
    total = 0.0
    for _ in range(n):
        person = uniform_respondent(rng, acquiescence=rng.gauss(0, 0.2))
        est = score(questions, person.answer_all(questions, rng))
        total += sum(abs(est[k] - v) for k, v in person.position.items()) / len(SUB_AXIS_KEYS)
    return total / n


def test_extended_quiz_recovers_positions_better_than_core():
    core, extended = mean_error(QUESTIONS), mean_error(EXTENDED_QUESTIONS)
    assert extended < 0.8 * core
    assert extended < 0.1


def test_extended_quiz_is_more_stable_between_sittings():
    def retest(questions):
        rng = random.Random(1)
        total = 0.0
        for _ in range(15):
            person = ideology_respondent(rng)
            a = score(questions, person.answer_all(questions, rng))
            b = score(questions, person.answer_all(questions, rng))
            total += sum(abs(a[k] - b[k]) for k in SUB_AXIS_KEYS) / len(SUB_AXIS_KEYS)
        return total / 15
    assert retest(EXTENDED_QUESTIONS) < 0.6 * retest(QUESTIONS)


def test_strong_positions_are_not_squeezed_on_extended_quiz():
    """A committed person (true +0.8) should be estimated near +0.8, not pulled to the centre."""
    rng = random.Random(2)
    from simulate import Respondent
    person = Respondent({k: 0.8 for k in SUB_AXIS_KEYS})
    est = score(EXTENDED_QUESTIONS, person.answer_all(EXTENDED_QUESTIONS, rng))
    assert sum(est.values()) / len(est) > 0.7


def test_partial_extended_answers_still_score():
    rng = random.Random(3)
    person = ideology_respondent(rng)
    answers = person.answer_all(EXTENDED_QUESTIONS, rng)
    partial = [a if i < 100 else None for i, a in enumerate(answers)]
    scores = score_answers(partial, EXTENDED_QUESTIONS, "extended").scores
    assert all(-1 <= v <= 1 for v in scores.values())
