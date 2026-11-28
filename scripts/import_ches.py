"""
Convert Chapel Hill Expert Survey (CHES) 2024 party positions into this
project's sub-axis scores in [-1, 1].

Usage:
    python scripts/import_ches.py PT          # print scores for Portugal

Downloads the CHES 2024 CSV on each run. Most sub-axes map onto one CHES
variable (0-10 scale, rescaled as (x - 5) / 5, oriented so +1 is the sub-axis'
positive pole). Some are derived, and `defence` has no CHES equivalent, so it
is left out and must be estimated by hand, as are the Technological sub-axes
(ai, biotech, innovation), which CHES doesn't ask about:

    speech      executive_power (no direct CHES variable; galtan was tried but mixes in
                social conservatism, making moderate conservatives look pro-censorship)
    gender      mean of womens_rights and lgbtq_rights
    nationhood  mean of multiculturalism and ethnic_minorities
    sovereignty eu_position, a 1-7 scale where 7 = strongly in favour of European
                integration, scaled by 0.75 so "strongly in favour" reads as committed
                membership (-0.75) rather than federalism (-1)

Also prints each party's cohesion: 1 minus the mean of CHES's internal-dissent
ratings (economy, GAL-TAN, EU, immigration) divided by 10.

CHES codebook: https://www.chesdata.eu/ches-europe/
"""

from __future__ import annotations

import csv
import io
import json
import sys
import urllib.request

CHES_URL = ("https://github.com/chesdata/chesdata.github.io/releases/download/"
            "ches-europe/CHES_2024_final_v2.csv")

# Sub-axis key -> CHES variables averaged for it (all 0-10, high = positive pole).
DIRECT = {
    "regulation": ["deregulation"],
    "fiscal": ["spendvtax"],
    "welfare": ["redistribution"],
    "ownership": ["lrecon"],
    "law_order": ["civlib_laworder"],
    "speech": ["executive_power"],
    "democracy": ["executive_power"],
    "gender": ["womens_rights", "lgbtq_rights"],
    "religion": ["religious_principles"],
    "morality": ["galtan"],
    "migration": ["immigrate_policy"],
    "nationhood": ["multiculturalism", "ethnic_minorities"],
    "trade": ["protectionism"],
    "climate": ["climate_change"],
    "conservation": ["environment"],
    "territory": ["regions"],  # 0 = strongly favours decentralisation
}

COUNTRY_CODES = {"PT": "12"}
SOVEREIGNTY_SCALE = 0.75
SPEECH_SCALE = 0.6


def convert(row: dict[str, str]) -> dict[str, float]:
    scores = {}
    for key, variables in DIRECT.items():
        value = sum(float(row[v]) for v in variables) / len(variables)
        scores[key] = round((value - 5) / 5, 2)
    scores["sovereignty"] = round(SOVEREIGNTY_SCALE * (4 - float(row["eu_position"])) / 3, 2)
    # Executive power is only a proxy for Expression (wanting a strong executive
    # isn't the same as wanting censorship), so it counts at 60% strength.
    scores["speech"] = round(scores["speech"] * SPEECH_SCALE, 2)
    return scores


DISSENT = ["lrecon_dissent", "galtan_dissent", "eu_dissent", "immigrate_dissent"]


def cohesion(row: dict[str, str]) -> float:
    """1 - mean internal dissent / 10: 1 = fully united, 0 = completely split."""
    return round(1 - sum(float(row[v]) for v in DISSENT) / len(DISSENT) / 10, 3)


def main() -> None:
    country = COUNTRY_CODES[sys.argv[1] if len(sys.argv) > 1 else "PT"]
    with urllib.request.urlopen(CHES_URL) as response:
        rows = csv.DictReader(io.StringIO(response.read().decode("utf-8")))
        parties = {r["party"]: {"scores": convert(r), "cohesion": cohesion(r),
                                "dissent": {k: float(r[v]) for k, v in zip(
                                    ("economy", "social", "eu", "immigration"), DISSENT)}}
                   for r in rows if r["country"] == country}
    print(json.dumps(parties, indent=2))


if __name__ == "__main__":
    main()
