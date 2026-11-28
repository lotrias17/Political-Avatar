"""Quiz scoring and profile persistence."""

import json

from avatar import PoliticalProfile, score_answers
from axes import SUB_AXIS_KEYS
from questions import QUESTIONS

from helpers import ideology, random_profiles


def test_acquiescence_cancels_out():
    """Agreeing (or disagreeing) with every statement must not push any slider."""
    for value in (1.0, 0.5, -0.5, -1.0):
        scores = score_answers([value] * len(QUESTIONS)).scores
        assert all(abs(v) < 1e-9 for v in scores.values()), value


def test_all_skipped_is_neutral():
    assert all(v == 0 for v in score_answers([None] * len(QUESTIONS)).scores.values())


def test_consistent_answers_reach_the_poles():
    for sign in (1, -1):
        answers = [sign * (1.0 if q.weights[next(iter(q.weights))] > 0 else -1.0) for q in QUESTIONS]
        scores = score_answers(answers).scores
        # Every sub-axis's main statements agree, so each lands near the pole.
        assert all(sign * v > 0.5 for v in scores.values()), scores


def test_scores_stay_in_range():
    for p in random_profiles(200):
        assert all(-1 <= v <= 1 for v in p.scores.values())


def test_single_direction_answers_use_that_direction():
    # Answer only the statements where agreeing means more regulation (negative weight).
    answers = [1.0 if q.weights.get("regulation", 0) < 0 else None for q in QUESTIONS]
    assert score_answers(answers).scores["regulation"] == -1.0


def test_json_roundtrip_keeps_everything():
    p = ideology("Monarchism")
    p.salience["welfare"] = 5
    p.delegation["army_model"] = "manual"
    restored = PoliticalProfile.from_json(p.to_json())
    assert restored.scores == p.scores
    assert restored.law_stances == p.law_stances
    assert restored.salience == p.salience and restored.delegation == p.delegation
    assert restored.ideology == "Monarchism"


def test_legacy_profiles_load():
    legacy = {"scores": {k: 0.0 for k in SUB_AXIS_KEYS}, "answers": [], "preset": "Green",
              "law_overrides": {"welfare": "poor_laws"}, "created_at": "2026-01-01"}
    p = PoliticalProfile.from_json(json.dumps(legacy))
    assert p.ideology == "Green"
    assert p.law_stances == {"welfare": {"poor_laws": 2}}
