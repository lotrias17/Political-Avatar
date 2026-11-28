"""
Rough budget impact of laws and bills.

Each fiscally relevant option has an approximate yearly net cost to the state
in % of GDP (spending minus any revenue it raises), from typical OECD
figures: e.g. public pensions ~12%, public healthcare ~7%, defence 1-5%. Only
differences matter: a bill's cost is the sum over its moves of
strength * (cost of target - cost of current law). Bills can override this
with a measured figure (Bill.details["cost_gdp"]) when the topic moves only
model the bill's ideological direction, not its size.

Costs are order-of-magnitude estimates for comparing bills, not forecasts.
"""

from __future__ import annotations

from laws import LAW_GROUP_BY_KEY

# (group, option) -> yearly net cost to the state, % of GDP. Options not listed cost 0.
COST_GDP: dict[tuple[str, str], float] = {
    **{("welfare", k): v for k, v in {
        "no_social_security": 0, "poor_laws": 0.5, "wage_subsidies": 1.5, "social_insurance": 4,
        "expanded_welfare_state": 8, "universal_basic_income": 20}.items()},
    **{("health_system", k): v for k, v in {
        "no_health_system": 0, "charitable_health_system": 0.5, "private_health_insurance": 2,
        "mixed_public_private_system": 5, "public_health_insurance": 7,
        "national_health_service": 7}.items()},
    # Pensions are counted here, not under Welfare.
    **{("pension_system", k): v for k, v in {
        "private_savings_only": 0, "individual_accounts": 0.5, "mixed_system": 5, "public_pay_as_you_go": 11,
        "universal_generous_pension": 14}.items()},
    **{("education_system", k): v for k, v in {
        "no_schools": 0, "religious_schools": 2, "private_schools": 1.5, "school_vouchers": 4.5,
        "public_schools": 5}.items()},
    **{("defence_spending", k): v for k, v in {
        "no_armed_forces": 0, "minimal_spending": 0.7, "moderate_spending": 1.5, "substantial_spending": 2.5,
        "high_spending": 4, "war_economy": 10}.items()},
    **{("army_model", k): v for k, v in {
        "professional_army": 0, "peasant_levies": 0.2, "national_militia": 0.2, "mass_conscription": 0.4}.items()},
    **{("housing_policy", k): v for k, v in {
        "rent_control": 0.1, "social_housing_program": 1.5}.items()},
    **{("climate_policy", k): v for k, v in {
        "voluntary_targets": 0.2, "carbon_pricing": -0.8, "decarbonization_mandates": 0.8}.items()},
    **{("energy_mix", k): v for k, v in {
        "balanced_mix": 0.2, "nuclear_and_renewables": 0.5, "renewables_only": 0.4}.items()},
    **{("policing", k): v for k, v in {
        "community_policing": 0.8, "local_police": 1.0, "tough_policing": 1.3, "militarized_police": 1.4}.items()},
    **{("criminal_justice", k): v for k, v in {
        "restorative_justice": 0.3, "rehabilitative_system": 0.5, "proportional_sentencing": 0.4,
        "punitive_system": 0.6, "zero_tolerance": 0.9}.items()},
    **{("drug_policy", k): v for k, v in {
        "harsh_prohibition": 0.3, "prohibition": 0.2, "decriminalization": 0.1, "regulated_legal_market": -0.2}.items()},
    **{("public_surveillance", k): v for k, v in {
        "limited_cctv": 0.02, "widespread_cctv": 0.08, "live_facial_recognition": 0.15}.items()},
    **{("nature_protection", k): v for k, v in {
        "environmental_review": 0.05, "protected_areas": 0.1, "rewilding": 0.3}.items()},
    **{("territorial_organization", k): v for k, v in {
        "unitary_with_autonomous_regions": 0.3, "regionalised_state": 0.6, "federal_state": 0.8,
        "confederation": 0.5}.items()},
    **{("supranational_integration", k): v for k, v in {"federal_union": 1.0}.items()},
    **{("historical_reparations", k): v for k, v in {
        "memorial_and_education": 0.02, "financial_reparations": 0.3}.items()},
    **{("minority_rights", k): v for k, v in {"affirmative_action": 0.1, "guaranteed_representation": 0.05}.items()},
    **{("internal_security", k): v for k, v in {"expanded_security_powers": 0.15, "secret_police": 0.3}.items()},
}

# How much 1% of GDP of net cost lowers a bill's score, for a user fully on the
# Balanced budget side of the Fiscal policy slider (half that at the centre,
# nothing at the Public spending pole).
COST_WEIGHT = 0.06


def option_cost(group: str, option: str) -> float:
    return COST_GDP.get((group, option), 0.0)


def bill_cost(bill, laws: dict[str, str]) -> float:
    """Yearly net cost to the state of a bill, % of GDP (negative = saves money)."""
    if bill.details and "cost_gdp" in bill.details:
        return bill.details["cost_gdp"]
    return round(sum(m.strength * (option_cost(m.group, m.target) - option_cost(m.group, laws[m.group]))
                     for m in bill.moves), 3)


def cost_level(gdp: float) -> str:
    size = abs(gdp)
    if size < 0.1:
        return "negligible"
    level = "low" if size < 0.5 else "medium" if size < 2 else "high"
    return level if gdp > 0 else f"saves_{level}"


def cost_penalty(gdp: float, fiscal: float) -> float:
    """Score change from a bill's cost for a user at `fiscal` (-1 public spending .. +1 balanced budget)."""
    return -COST_WEIGHT * gdp * (fiscal + 1) / 2


def _check() -> None:
    for (group, option) in COST_GDP:
        LAW_GROUP_BY_KEY[group].option(option)


_check()
