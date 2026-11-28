"""Learning from the user's votes, and confidence per topic (avatar.py)."""

import copy
import json

import pytest

from avatar import CONFIDENCE_HIGH, VOTE_ORDER, PoliticalProfile
from bills import COUNTRIES, EXAMPLE_BILLS, bills_for, load_baseline
from laws import LAW_GROUP_BY_KEY

from helpers import baseline, ideology


def bill_named(prefix):
    return next(b for b in EXAMPLE_BILLS if b.title.startswith(prefix))


def other_choice(choice):
    return "NO" if choice == "YES" else "YES"


@pytest.mark.parametrize("bill", bills_for(baseline()), ids=lambda b: b.title[:30])
def test_override_makes_the_avatar_vote_like_you(bill):
    profile = ideology("Social democracy")
    profile.law_stances = {}  # only inferred stances, which learning may change
    avatar = profile.vote_on(bill, baseline()).choice
    for choice in VOTE_ORDER:
        if choice == avatar:
            continue
        p = copy.deepcopy(profile)
        p.record_vote(bill, baseline(), choice)
        assert p.vote_on(bill, baseline()).choice == choice


def test_approval_changes_nothing():
    profile = ideology("Liberalism")
    bill = bill_named("Create a regulated cannabis market")
    choice = profile.vote_on(bill, baseline()).choice
    before = copy.deepcopy(profile)
    entry = profile.record_vote(bill, baseline(), choice)
    assert entry["you"] == entry["avatar"] == choice
    assert profile.learned == {} and profile.scores == before.scores


def test_your_own_ratings_are_never_changed():
    bill = bill_named("Create a regulated cannabis market")
    profile = ideology("Liberalism")
    group = LAW_GROUP_BY_KEY["drug_policy"]
    profile.set_stance(group, group.option("regulated_legal_market"), 2)
    profile.set_stance(group, group.option(baseline().laws["drug_policy"]), -2)
    assert profile.vote_on(bill, baseline()).choice == "YES"
    profile.record_vote(bill, baseline(), "NO")
    assert profile.law_stances["drug_policy"] == {"regulated_legal_market": 2, baseline().laws["drug_policy"]: -2}
    assert profile.learned == {}
    assert profile.vote_on(bill, baseline()).choice == "YES"  # your ratings decide; logged only


def test_learned_stances_are_marked():
    profile = ideology("Social democracy")
    bill = bill_named("Introduce a Universal Basic Income")
    choice = other_choice(profile.vote_on(bill, baseline()).choice)
    profile.record_vote(bill, baseline(), choice)
    group = LAW_GROUP_BY_KEY["welfare"]
    assert profile.stance(group, group.option("universal_basic_income"))[1] == "learned"


def test_undo_restores_the_profile_exactly():
    profile = ideology("Conservatism")
    original = copy.deepcopy(profile)
    for bill in bills_for(baseline()):
        profile.record_vote(bill, baseline(), other_choice(profile.vote_on(bill, baseline()).choice))
    while profile.vote_log:
        profile.undo_vote(len(profile.vote_log) - 1)
    assert profile.learned == {}
    assert profile.scores == pytest.approx(original.scores)


def test_voting_again_replaces_the_earlier_vote():
    profile = ideology("Liberalism")
    bill = bill_named("Cut immigration quotas")
    profile.record_vote(bill, baseline(), "YES")
    profile.record_vote(bill, baseline(), "NO")
    assert [e["you"] for e in profile.vote_log] == ["NO"]
    assert profile.record_vote(bill, baseline(), None) is None
    assert profile.vote_log == [] and profile.learned == {}


def test_sliders_drift_only_after_repeated_overrides():
    # Two bills pushing Migration the same way: a liberal avatar votes NO on both.
    profile = ideology("Social liberalism")
    cut = bill_named("Cut immigration quotas")
    assert profile.vote_on(cut, baseline()).choice == "NO"
    first = profile.record_vote(cut, baseline(), "YES")
    assert first["slider_deltas"] == {}
    before = profile.scores["migration"]
    other = PoliticalProfile.from_json(profile.to_json())
    other.vote_log.append(dict(first, bill="An earlier bill"))  # pretend a second, earlier override
    second = other.record_vote(cut, baseline(), "YES")
    assert second["slider_deltas"].get("migration", 0) > 0
    assert other.scores["migration"] > before


def test_log_survives_json_round_trip():
    profile = ideology("Liberalism")
    bill = bill_named("Create a regulated cannabis market")
    profile.record_vote(bill, baseline(), "NO")
    loaded = PoliticalProfile.from_json(profile.to_json())
    assert loaded.vote_log == json.loads(json.dumps(profile.vote_log))
    assert loaded.vote_on(bill, baseline()).choice == profile.vote_on(bill, baseline()).choice


def test_confidence_rises_with_your_ratings():
    profile = ideology("Social democracy")
    group = LAW_GROUP_BY_KEY["drug_policy"]
    base = profile.confidence(group)
    profile.set_stance(group, group.option("decriminalization"), 2)
    assert profile.confidence(group) > base
    assert profile.confidence(group) >= CONFIDENCE_HIGH


def test_overrides_lower_confidence():
    profile = ideology("Social democracy")
    bill = bill_named("Create a regulated cannabis market")
    group = LAW_GROUP_BY_KEY["drug_policy"]
    base = profile.confidence(group)
    profile.record_vote(bill, baseline(), other_choice(profile.vote_on(bill, baseline()).choice))
    assert profile.confidence(group) < base


def test_suggested_delegation():
    profile = ideology("Social democracy")
    group = LAW_GROUP_BY_KEY["drug_policy"]
    profile.salience[group.key] = 5
    assert profile.suggested_delegation(group) == "manual"
    profile.salience[group.key] = 1
    profile.set_stance(group, group.option("decriminalization"), 2)
    assert profile.suggested_delegation(group) == "auto"
    profile.salience[group.key] = 3
    assert profile.suggested_delegation(group) == "copilot"


@pytest.mark.parametrize("country", COUNTRIES)
def test_votes_are_kept_per_country(country):
    b = load_baseline(country)
    profile = ideology("Social democracy")
    shared = next(x for x in bills_for(b) if not x.countries)
    profile.record_vote(shared, b, "YES")
    other = next(load_baseline(c) for c in COUNTRIES if c != country)
    assert profile.recorded_vote(shared, b) is not None
    assert profile.recorded_vote(shared, other) is None


def test_bill_countries_exist():
    names = {load_baseline(c).country for c in COUNTRIES}
    for bill in EXAMPLE_BILLS:
        assert set(bill.countries) <= names, bill.title


def test_dealbreaker_forces_no_and_penalises_parties():
    profile = ideology("Social liberalism")
    profile.law_stances = {}
    bill = bill_named("Cut immigration quotas")
    # A bill that is mostly fine but worsens a red-line topic.
    from bills import Bill, Move
    mixed = Bill("Mixed", (Move("migration", "closed_borders", 0.1), Move("drug_policy", "regulated_legal_market")))
    assert profile.vote_on(mixed, baseline()).choice != "NO" or profile.vote_on(bill, baseline()).choice == "NO"
    before = {m.party.abbreviation: m.total for m in profile.party_matches(baseline())}
    profile.dealbreakers = ["migration"]
    vote = profile.vote_on(mixed, baseline())
    assert vote.choice == "NO" and vote.red_lines == ["migration"]
    after = {m.party.abbreviation: m for m in profile.party_matches(baseline())}
    assert after["CH"].red_lines == ["migration"] and after["CH"].total < before["CH"]
    assert after["L"].red_lines == [] and after["L"].total == pytest.approx(before["L"])


def test_reset_clears_the_dealbreaker():
    profile = ideology("Liberalism")
    profile.dealbreakers = ["migration"]
    profile.reset_group(LAW_GROUP_BY_KEY["migration"])
    assert profile.dealbreakers == []
