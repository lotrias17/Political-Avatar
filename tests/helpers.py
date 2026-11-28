"""Shared fixtures-as-functions for the test modules."""

from __future__ import annotations

import random
from functools import lru_cache

from avatar import PoliticalProfile, score_answers
from axes import SUB_AXIS_KEYS
from bills import load_baseline
from ideologies import find_ideology
from questions import LIKERT, QUESTIONS

LIKERT_VALUES = [v for _, v in LIKERT.values()]


@lru_cache(maxsize=None)
def baseline():
    return load_baseline()


def random_profiles(n: int, seed: int = 0) -> list[PoliticalProfile]:
    """Profiles from uniformly random quiz answers (not realistic voters: mixed views)."""
    rng = random.Random(seed)
    return [score_answers([rng.choice(LIKERT_VALUES) for _ in QUESTIONS]) for _ in range(n)]


def profile_with(default: float = 0.0, **scores: float) -> PoliticalProfile:
    base = {k: default for k in SUB_AXIS_KEYS}
    base.update(scores)
    return PoliticalProfile(scores=base)


def ideology(name: str) -> PoliticalProfile:
    return PoliticalProfile.from_ideology(find_ideology(name))


def seated_ranking(profile: PoliticalProfile) -> list[str]:
    return [m.party.abbreviation for m in profile.party_matches(baseline()) if m.party.seats]
