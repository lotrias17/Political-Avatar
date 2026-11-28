"""How the avatar infers its position on each law group."""

import pytest

from laws import LAW_GROUP_BY_KEY, LAW_GROUPS

from expectations import IDEOLOGY_LAWS
from helpers import ideology, profile_with, random_profiles

PROFILES = random_profiles(300, seed=1)


@pytest.mark.parametrize("name", sorted(IDEOLOGY_LAWS))
def test_ideology_laws(name):
    p = ideology(name)
    for group_key, acceptable in IDEOLOGY_LAWS[name].items():
        chosen = p.law_position(LAW_GROUP_BY_KEY[group_key]).option.key
        assert chosen in acceptable, f"{name} / {group_key}: got {chosen}"


def test_non_inferable_options_are_never_inferred():
    for p in PROFILES:
        for g in LAW_GROUPS:
            assert p.law_position(g).option.inferable, (g.key, p.scores)


def test_gated_options_need_authoritarian_civil_axis():
    for p in PROFILES:
        civil = p.broad_scores()["civil"]
        for g in LAW_GROUPS:
            option = p.law_position(g).option
            if option.min_civil is not None:
                assert civil >= option.min_civil, (g.key, option.key, civil)


def test_neutral_profile_gets_mainstream_democratic_laws():
    p = profile_with()
    picks = {g.key: p.law_position(g).option.key for g in LAW_GROUPS}
    assert picks["distribution_of_power"] == "universal_suffrage"
    assert picks["free_speech"] == "protected_speech"
    assert picks["migration"] == "migration_controls"
    assert picks["slavery"] == "slavery_banned"
    assert picks["rights_of_women"] in {"women_s_suffrage", "gender_equality_laws"}


def test_stated_stance_overrides_inference():
    p = profile_with()
    group = LAW_GROUP_BY_KEY["governance_principles"]
    p.set_stance(group, group.option("monarchy"), 2)
    assert p.law_position(group).option.key == "monarchy"


def test_users_can_endorse_historical_options():
    p = profile_with()
    group = LAW_GROUP_BY_KEY["slavery"]
    assert p.stance(group, group.option("debt_slavery"))[0] == -2
    p.set_stance(group, group.option("debt_slavery"), 2)
    assert p.law_position(group).option.key == "debt_slavery"


SINGLE_AXIS_GROUPS = [g for g in LAW_GROUPS if len(g.sub_axes) == 1]


@pytest.mark.parametrize("group", SINGLE_AXIS_GROUPS, ids=lambda g: g.key)
def test_single_axis_groups_are_monotonic(group):
    """Moving the slider one way must never move the chosen option back the other way."""
    axis = group.sub_axes[0]
    last = None
    for step in range(-20, 21):
        option = profile_with(**{axis: step / 20}).law_position(group).option
        position = option.position[axis]
        if last is not None:
            assert position >= last - 1e-9, f"{group.key}: {last} then {position} at {step / 20}"
        last = position
