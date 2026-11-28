"""Party identification and ideology matching."""

import pytest

from avatar import party_avatar
from laws import LAW_GROUP_BY_KEY

from expectations import IDEOLOGY_TOP_PARTY
from helpers import baseline, ideology, profile_with, random_profiles, seated_ranking


@pytest.mark.parametrize("party", baseline().parties, ids=lambda p: p.abbreviation)
def test_party_clone_ranks_its_party_first(party):
    matches = party_avatar(party).party_matches(baseline())
    best = max(matches, key=lambda m: m.total)
    assert best.party is party, f"{party.abbreviation} clone matched {best.party.abbreviation}"


@pytest.mark.parametrize("name", sorted(IDEOLOGY_TOP_PARTY))
def test_ideology_top_party(name):
    top = seated_ranking(ideology(name))[0]
    assert top in IDEOLOGY_TOP_PARTY[name], f"{name}: top party {top}"


def test_scores_in_range_and_seated_first():
    for p in random_profiles(30, seed=2):
        matches = p.party_matches(baseline())
        assert all(0 <= x <= 1 for m in matches for x in (m.total, m.values, m.laws))
        seats = [m.party.seats > 0 for m in matches]
        assert seats == sorted(seats, reverse=True)


def test_progressives_rank_left_over_right():
    """Socially progressive, not nationalist or authoritarian: BE above Chega, PS above PSD."""
    profiles = [p for p in random_profiles(300, seed=3)
                if (s := p.broad_scores())["societal"] < -0.2 and s["civil"] < 0.1 and s["diplomatic"] < 0.1]
    assert len(profiles) >= 10
    bad = []
    for p in profiles:
        order = seated_ranking(p)
        if order.index("CH") < order.index("BE") or order.index("PPD/PSD") < order.index("PS"):
            bad.append(p.broad_scores())
    assert len(bad) <= len(profiles) // 10, bad


def test_opposite_poles_dislike_each_other():
    left = ideology("Democratic socialism").party_matches(baseline())
    right = ideology("National conservatism").party_matches(baseline())
    score = {m.party.abbreviation: m.total for m in left}
    assert score["BE"] > 0.75 > 0.3 > score["CH"]
    score = {m.party.abbreviation: m.total for m in right}
    assert score["CH"] > 0.75 > 0.3 > score["BE"]


@pytest.mark.parametrize("axis,party_up,party_down", [
    ("gender", "CH", "BE"), ("migration", "CH", "L"), ("ownership", "IL", "PCP"),
    ("climate", "CH", "PAN"), ("sovereignty", "PCP", "L"),
])
def test_moving_a_slider_moves_matches(axis, party_up, party_down):
    """Leaning further towards a party's side on one slider must not lower that party's match."""
    base = ideology("Centrism")
    def match(value):
        p = profile_with(**{**base.scores, axis: value})
        return {m.party.abbreviation: m.total for m in p.party_matches(baseline())}
    low, high = match(-0.8), match(0.8)
    assert high[party_up] > low[party_up]
    assert high[party_down] < low[party_down]


def test_consensus_laws_do_not_affect_matching():
    """Every party bans slavery, so a stance on it can't tell parties apart."""
    p = ideology("Social democracy")
    before = {m.party.abbreviation: m.total for m in p.party_matches(baseline())}
    group = LAW_GROUP_BY_KEY["slavery"]
    p.set_stance(group, group.option("slavery_banned"), -2)
    after = {m.party.abbreviation: m.total for m in p.party_matches(baseline())}
    assert before == after


def test_closest_ideology_of_each_ideology_is_itself():
    from ideologies import IDEOLOGIES
    wrong = []
    for i in IDEOLOGIES:
        best = ideology(i.name).closest_ideologies(1)[0][0]
        if best.name != i.name:
            wrong.append((i.name, best.name))
    assert wrong == []


def test_value_examples_lean_your_way():
    """Examples on an axis are laws you prefer that lean the way you lean, over one leaning the other way."""
    from axes import AXES
    for name in ("Social democracy", "Conservatism"):
        p = ideology(name)
        for axis in AXES:
            keys = {s.key for s in axis.sub_axes}
            sign = 1 if p.broad_scores()[axis.key] >= 0 else -1
            for group, prefer, over, _ in p.value_examples(axis.key):
                on = [k for k in group.sub_axes if k in keys]
                side = lambda o: sign * sum(o.position[k] for k in on) / len(on)
                assert prefer is p.law_position(group).option
                assert side(prefer) > 0.1 and side(over) < side(prefer)
    assert len(ideology("Social democracy").value_examples("economic")) == 3
