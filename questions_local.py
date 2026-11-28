"""
Country versions of statements that name one region's institutions.

The quiz was written for Portugal, so some statements are about the EU, the
euro or NATO. For other countries those are swapped for a local equivalent
with the same direction and the same extremity (how strong a view agreeing
takes), so scoring is unchanged: the statement keeps its weights and its
place in the answer list; only its text differs. Keys are the original
English statements; countries are Baseline.country names.
"""

from __future__ import annotations

LOCAL_STATEMENTS: dict[str, dict[str, str]] = {
    "Peru": {
        "International bodies like the UN or EU should have more say over national policy.":
            "International bodies like the UN or the Organization of American States should have more say over national policy.",
        "Free movement of people should extend beyond the EU to partner countries.":
            "Free movement of people should extend across all of South America.",
        "The EU has too much power over member states.":
            "International courts like the Inter-American Court have too much power over our country.",
        "Our country should be able to ignore EU rules that harm its interests.":
            "Our country should be able to ignore international rulings that harm its interests.",
        "Our country should leave the euro.":
            "Our country should leave the Andean Community.",
        "We should hold a referendum on leaving the EU.":
            "We should hold a referendum on leaving the Inter-American human rights system.",
        "Our country should leave the EU.":
            "Our country should withdraw from the Inter-American Court of Human Rights.",
        "Being in the EU has been good for our country.":
            "Being part of the Andean Community has been good for our country.",
        "The EU should decide more issues by majority vote.":
            "The Andean Community should take more decisions by majority vote, binding on every member.",
        "The EU should be able to raise its own taxes.":
            "A South American union should be able to raise its own taxes.",
        "The EU should have a common army.":
            "South American countries should build a common defence force.",
        "The president of the European Commission should be directly elected.":
            "Latin America should have a regional parliament with real powers, elected directly by its citizens.",
        "Foreign policy should be decided at EU level, not by each country.":
            "Foreign policy should be decided jointly by South American countries, not by each country alone.",
        "The EU should become a single federal state.":
            "South America should become a single federal state.",
        "The EU should sign more free trade agreements.":
            "Our country should sign more free trade agreements.",
        "Our country should leave NATO.":
            "Our country should end its military cooperation with the United States.",
        "The EU ban on new petrol cars should be scrapped.":
            "Fuel subsidies should be kept even if they increase emissions.",
        "The EU regulates technology too much.":
            "Our country regulates technology too much.",
    },
}


# Brazil: as Peru, with Mercosur instead of the Andean Community.
LOCAL_STATEMENTS["Brazil"] = {
    **LOCAL_STATEMENTS["Peru"],
    "Our country should leave the euro.":
        "Our country should leave Mercosur.",
    "Being in the EU has been good for our country.":
        "Being part of Mercosur has been good for our country.",
    "The EU should decide more issues by majority vote.":
        "Mercosur should take more decisions by majority vote, binding on every member.",
}

# The United States is in NATO, so those statements stay.
LOCAL_STATEMENTS["United States"] = {
    "International bodies like the UN or EU should have more say over national policy.":
        "International bodies like the UN should have more say over national policy.",
    "Free movement of people should extend beyond the EU to partner countries.":
        "Free movement of people should be allowed between the United States, Canada and Mexico.",
    "The EU has too much power over member states.":
        "International organisations like the UN have too much power over our country.",
    "Our country should be able to ignore EU rules that harm its interests.":
        "Our country should be able to ignore international rulings that harm its interests.",
    "Our country should leave the euro.":
        "Our country should leave the World Trade Organization.",
    "We should hold a referendum on leaving the EU.":
        "We should hold a national vote on leaving the United Nations.",
    "Our country should leave the EU.":
        "Our country should leave the United Nations.",
    "Being in the EU has been good for our country.":
        "Membership of international organisations has been good for our country.",
    "The EU should decide more issues by majority vote.":
        "Trade disputes should be settled by binding rulings of international tribunals.",
    "The EU should be able to raise its own taxes.":
        "International bodies should be able to set global taxes, such as a minimum tax on corporations.",
    "The EU should have a common army.":
        "NATO allies should merge more of their forces under joint command.",
    "The president of the European Commission should be directly elected.":
        "There should be a directly elected world parliament at the UN.",
    "Foreign policy should be decided at EU level, not by each country.":
        "Foreign policy should be agreed jointly with our allies, not decided by our country alone.",
    "The EU should become a single federal state.":
        "North America should become a single federal union.",
    "The EU should sign more free trade agreements.":
        "Our country should sign more free trade agreements.",
    "The EU ban on new petrol cars should be scrapped.":
        "Rules phasing out new petrol cars should be scrapped.",
    "The EU regulates technology too much.":
        "Our country regulates technology too much.",
}


def local_text(text: str, country: str) -> str:
    """The statement as shown in `country` (the original when there is no local version)."""
    return LOCAL_STATEMENTS.get(country, {}).get(text, text)
