"""Status-quo voting on bills."""

from bills import Baseline, Bill, Move, EXAMPLE_BILLS
from laws import LAW_GROUP_BY_KEY

from helpers import baseline, profile_with

WELFARE = LAW_GROUP_BY_KEY["welfare"]
ARMY = LAW_GROUP_BY_KEY["army_model"]
UBI = Bill("UBI", (Move("welfare", "universal_basic_income"),))


def stated(current: int, target: int):
    # fiscal = -1 (Public spending): the bill's budget cost doesn't count, so only stances decide.
    p = profile_with(fiscal=-1.0)
    p.set_stance(WELFARE, WELFARE.option("old_age_pension"), current)
    p.set_stance(WELFARE, WELFARE.option("universal_basic_income"), target)
    return p


def test_improvement_gets_yes_and_downgrade_gets_no():
    assert stated(-2, 2).vote_on(UBI, baseline()).choice == "YES"
    assert stated(2, -2).vote_on(UBI, baseline()).choice == "NO"
    assert stated(1, 1).vote_on(UBI, baseline()).choice == "ABSTAIN"


def test_imperfect_compromise_still_gets_yes():
    """Moving from a disliked law to a merely acceptable one is a YES, not a NO."""
    p = profile_with()
    p.set_stance(WELFARE, WELFARE.option("old_age_pension"), -1)
    p.set_stance(WELFARE, WELFARE.option("universal_basic_income"), 1)
    p.set_stance(WELFARE, WELFARE.option("wage_subsidies"), 2)  # the user's ideal is elsewhere
    assert p.vote_on(UBI, baseline()).choice == "YES"


def test_partial_moves_scale_the_score():
    full = stated(-1, 1).vote_on(UBI, baseline()).score
    half = stated(-1, 1).vote_on(Bill("half", (Move("welfare", "universal_basic_income", 0.5),)),
                                 baseline()).score
    assert abs(half - full / 2) < 1e-9


def test_salience_resolves_trade_offs():
    bill = Bill("package", (Move("welfare", "universal_basic_income"), Move("army_model", "mass_conscription")))
    p = stated(-2, 2)  # likes the welfare part
    p.set_stance(ARMY, ARMY.option("professional_army"), 2)
    p.set_stance(ARMY, ARMY.option("mass_conscription"), -2)  # hates the army part
    p.salience["welfare"], p.salience["army_model"] = 5, 1
    assert p.vote_on(bill, baseline()).choice == "YES"
    p.salience["welfare"], p.salience["army_model"] = 1, 5
    assert p.vote_on(bill, baseline()).choice == "NO"


def test_strictest_delegation_mode_applies():
    bill = Bill("package", (Move("welfare", "universal_basic_income"), Move("army_model", "mass_conscription")))
    p = profile_with()
    p.delegation["welfare"] = "auto"
    assert p.vote_on(bill, baseline()).mode == "copilot"  # army_model keeps the default
    p.delegation["army_model"] = "manual"
    assert p.vote_on(bill, baseline()).mode == "manual"


def test_vote_depends_on_status_quo():
    other = Baseline("Elsewhere", {**baseline().laws, "welfare": "no_social_security"})
    p = stated(1, 1)
    p.set_stance(WELFARE, WELFARE.option("no_social_security"), -2)
    assert p.vote_on(UBI, baseline()).choice == "ABSTAIN"
    assert p.vote_on(UBI, other).choice == "YES"


def test_example_bills_vote_without_errors():
    p = profile_with()
    for bill in EXAMPLE_BILLS:
        assert p.vote_on(bill, baseline()).choice in {"YES", "NO", "ABSTAIN"}


def test_budget_cost_counts_against_costly_bills():
    """Indifferent between the options: a budget-minded user rejects the costly bill."""
    p = stated(1, 1)
    vote = p.vote_on(UBI, baseline())
    assert vote.cost > 5 and vote.cost_effect == 0 and vote.choice == "ABSTAIN"
    p.scores["fiscal"] = 1.0
    vote = p.vote_on(UBI, baseline())
    assert vote.cost_effect < -0.2 and vote.choice == "NO"


def test_bill_cost_override():
    from bills import REAL_BILLS
    from budget import bill_cost
    assert bill_cost(REAL_BILLS[0], baseline().laws) == REAL_BILLS[0].details["cost_gdp"]
