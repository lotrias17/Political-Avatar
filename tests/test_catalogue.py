"""Integrity of the static data: axes, questions, laws, ideologies, baseline."""

from collections import Counter

import pytest

from axes import AXES, SUB_AXIS_KEYS
from bills import COUNTRIES, EXAMPLE_BILLS, bills_for, load_baseline
from ideologies import IDEOLOGIES, find_ideology
from laws import LAW_GROUPS
from questions import QUESTIONS

from helpers import baseline


def test_sub_axis_keys_unique():
    assert len(SUB_AXIS_KEYS) == len(set(SUB_AXIS_KEYS))


@pytest.mark.parametrize("key", SUB_AXIS_KEYS)
def test_every_sub_axis_has_questions_in_both_directions(key):
    weights = [q.weights[key] for q in QUESTIONS if key in q.weights]
    assert any(w > 0 for w in weights), f"{key}: no statement pushes towards +1"
    assert any(w < 0 for w in weights), f"{key}: no statement pushes towards -1"


def test_questions_only_use_known_axes():
    for q in QUESTIONS:
        assert set(q.weights) <= set(SUB_AXIS_KEYS), q.text


def test_law_keys_unique():
    assert len({g.key for g in LAW_GROUPS}) == len(LAW_GROUPS)
    for g in LAW_GROUPS:
        keys = [o.key for o in g.options]
        assert len(keys) == len(set(keys)), g.name


@pytest.mark.parametrize("group", LAW_GROUPS, ids=lambda g: g.key)
def test_law_group_is_consistent(group):
    axes = set(group.sub_axes)
    assert axes <= set(SUB_AXIS_KEYS)
    assert set(group.weights) <= axes
    assert all(0 < w <= 1 for w in group.weights.values())
    for option in group.options:
        assert set(option.position) == axes, option.name
        assert all(-1 <= v <= 1 for v in option.position.values()), option.name
        if option.min_civil is not None:
            assert option.inferable, f"{option.name}: gated and non-inferable at once"
    assert any(o.inferable and o.min_civil is None for o in group.options), \
        f"{group.name}: a non-authoritarian user must always have an inferable option"


def test_ideology_names_unique():
    names = Counter(n.lower() for i in IDEOLOGIES for n in (i.name, *i.aliases))
    assert [n for n, c in names.items() if c > 1] == []


def test_ideology_scores_in_range():
    for i in IDEOLOGIES:
        assert all(-1 <= v <= 1 for v in i.scores().values()), i.name


# Seats in each country's (lower) chamber.
CHAMBER_SEATS = {"portugal": 230, "peru": 130, "spain": 350, "brazil": 513, "united_states": 435,
                 "germany": 630, "france": 565, "italy": 400, "czechia": 200}  # France: 12 non-attached left out


def test_every_country_has_a_chamber_size():
    assert sorted(CHAMBER_SEATS) == COUNTRIES


@pytest.mark.parametrize("country", COUNTRIES)
def test_baseline_has_current_law_for_every_group(country):
    laws = load_baseline(country).laws
    for g in LAW_GROUPS:
        g.option(laws[g.key])


@pytest.mark.parametrize("country", COUNTRIES)
def test_baseline_parties(country):
    parties = load_baseline(country).parties
    assert len({p.abbreviation for p in parties}) == len(parties)
    assert sum(p.seats for p in parties) == CHAMBER_SEATS[country]
    for p in parties:
        assert set(p.scores) == set(SUB_AXIS_KEYS), p.abbreviation
        assert all(-1 <= v <= 1 for v in p.scores.values()), p.abbreviation
        assert p.confidence in {"medium", "low"}
        assert p.seats == 0 or p.votes > 0, f"{p.abbreviation} has seats but no votes"
        for name in p.ideologies:
            find_ideology(name)


def test_unknown_axes_are_filled_with_average():
    mrpp = next(p for p in baseline().parties if p.abbreviation == "PCTP/MRPP")
    assert "territory" in mrpp.unknown
    psd = next(p for p in baseline().parties if p.abbreviation == "PPD/PSD")
    assert psd.unknown == ()


@pytest.mark.parametrize("country", COUNTRIES)
def test_example_bills_apply_to_baseline(country):
    b = load_baseline(country)
    assert len(bills_for(b)) >= 5
    laws = b.laws
    for bill in bills_for(b):
        for move in bill.moves:
            assert laws[move.group] != move.target, f"{bill.title}: moves to the current law"


def test_broad_axes_cover_all_sub_axes():
    assert sorted(s.key for a in AXES for s in a.sub_axes) == sorted(SUB_AXIS_KEYS)


def test_local_statements_replace_real_statements():
    from questions_extended import EXTENDED_QUESTIONS
    from questions_local import LOCAL_STATEMENTS

    texts = {q.text for q in EXTENDED_QUESTIONS}
    names = {load_baseline(c).country for c in COUNTRIES}
    for country, versions in LOCAL_STATEMENTS.items():
        assert country in names
        assert set(versions) <= texts, set(versions) - texts


@pytest.mark.parametrize("country, pattern", [
    ("Peru", r"\bEU\b|European|\beuro\b|NATO"),
    ("Brazil", r"\bEU\b|European|\beuro\b|NATO"),
    ("United States", r"\bEU\b|European|\beuro\b"),
])
def test_no_eu_statements_outside_europe(country, pattern):
    import re
    from questions_extended import EXTENDED_QUESTIONS
    from questions_local import local_text

    for q in EXTENDED_QUESTIONS:
        assert not re.search(pattern, local_text(q.text, country)), q.text
