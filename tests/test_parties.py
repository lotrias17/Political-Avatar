"""Plausibility of the party data: each party's own avatar should hold sensible positions."""

import pytest

from avatar import party_avatar
from bills import EXAMPLE_BILLS
from laws import LAW_GROUP_BY_KEY, LAW_GROUPS

from expectations import PARTY_LAWS, PARTY_VOTES
from helpers import baseline

PARTIES = {p.abbreviation: p for p in baseline().parties}


@pytest.mark.parametrize("abbr", sorted(PARTY_LAWS))
def test_party_law_positions(abbr):
    avatar = party_avatar(PARTIES[abbr])
    for group_key, acceptable in PARTY_LAWS[abbr].items():
        chosen = avatar.law_position(LAW_GROUP_BY_KEY[group_key]).option.key
        assert chosen in acceptable, f"{abbr} / {group_key}: got {chosen}"


@pytest.mark.parametrize("abbr", [p.abbreviation for p in baseline().parties if p.seats])
def test_no_parliamentary_party_infers_dictatorship(abbr):
    """No democratic party's data should imply autocracy, secret police, etc."""
    avatar = party_avatar(PARTIES[abbr])
    for g in LAW_GROUPS:
        option = avatar.law_position(g).option
        assert option.min_civil is None or option.min_civil < 0.85, f"{abbr} / {g.key}: {option.key}"
        assert option.inferable or option.key in PARTIES[abbr].laws.values(), f"{abbr} / {g.key}: {option.key}"


@pytest.mark.parametrize("prefix", sorted(PARTY_VOTES))
def test_party_votes_on_example_bills(prefix):
    bill = next(b for b in EXAMPLE_BILLS if b.title.startswith(prefix))
    for abbr, expected in PARTY_VOTES[prefix].items():
        assert party_avatar(PARTIES[abbr]).vote_on(bill, baseline()).choice == expected, abbr


def test_party_avatars_reproduce_real_votes():
    from avatar import party_avatar
    from bills import REAL_BILLS, load_baseline
    b = load_baseline("portugal")
    bill = REAL_BILLS[0]
    real = bill.details["real_vote"]
    for party in b.parties:
        for choice in ("YES", "NO", "ABSTAIN"):
            if party.abbreviation in real[choice]:
                assert party_avatar(party, b).vote_on(bill, b).choice == choice, party.abbreviation
