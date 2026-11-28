"""Simulated citizens and bridging clusters (simulation.py)."""

import pytest

from bills import COUNTRIES, load_baseline
from simulation import Settings, kmeans, population, simulate


@pytest.mark.parametrize("country", COUNTRIES)
def test_population_is_valid(country):
    b = load_baseline(country)
    citizens = population(b, 200, seed=2)
    assert len(citizens) == 200
    assert all(-1 <= v <= 1 for c in citizens for v in c.profile.scores.values())
    assert all(c.party in {p.abbreviation for p in b.parties} for c in citizens)


def test_bias_shifts_the_population():
    b = load_baseline("portugal")
    plain = population(b, 300, seed=4)
    leaning = population(b, 300, seed=4, settings=Settings(bias=(("economic", 0.4),)))
    mean = lambda cs: sum(c.profile.broad_scores()["economic"] for c in cs) / len(cs)
    assert mean(leaning) > mean(plain) + 0.25


def test_kmeans_separates_obvious_groups():
    points = [[0.0, 0.0]] * 10 + [[5.0, 5.0]] * 6
    labels = kmeans(points, 2, seed=1)
    assert labels[:10] == [0] * 10 and labels[10:] == [1] * 6


def test_simulation_is_deterministic_per_seed():
    b = load_baseline("portugal")
    a1 = simulate(b, 40, seed=5)
    a2 = simulate(b, 40, seed=5)
    assert a1["avatars"] == a2["avatars"]
    assert [x["citizens"] for x in a1["bills"]] == [x["citizens"] for x in a2["bills"]]


def test_cohesive_blocs_separate_more():
    b = load_baseline("portugal")
    loose = simulate(b, 150, seed=1, settings=Settings(archetypes=6, cohesion=0.0))
    tight = simulate(b, 150, seed=1, settings=Settings(archetypes=6, cohesion=1.0))
    assert tight["separation"] > loose["separation"]
    assert len(tight["clusters"]) >= 3
