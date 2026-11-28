"""
Status quo baselines, parties and bills.

A baseline is a country's current law in every law group plus its registered
parties, stored as JSON in baselines/<country>.json. Each party has sub-axis
scores (see scripts/import_ches.py for where they come from) and optionally a
few explicitly known law positions. A bill is a set of moves, each shifting one law group
from its current option towards a target option, fully or partially ("moves
20% towards Private Health Insurance"). The avatar votes on a bill by asking
whether it improves on the status quo, not whether it is ideal.

Bills are written by hand for now; later an LLM can translate real
legislation into this format (see TODO.md).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from axes import SUB_AXIS_KEYS
from ideologies import find_ideology
from laws import LAW_GROUP_BY_KEY, LAW_GROUPS

BASELINE_DIR = Path(__file__).parent / "baselines"
DEFAULT_COUNTRY = "portugal"
# Every baseline shipped in baselines/, by file name (the key the API uses).
COUNTRIES = sorted(p.stem for p in BASELINE_DIR.glob("*.json"))


@dataclass(frozen=True)
class Party:
    abbreviation: str
    name: str
    position: str           # left-right label as usually described
    ideologies: tuple[str, ...]
    seats: int              # seats in the national parliament
    votes: int              # national votes in the last election (0 if not reported)
    confidence: str         # "medium" (expert survey) or "low" (hand estimate)
    cohesion: float | None  # 1 = fully united on its positions, None = unknown (see import_ches.py)
    dissent: dict[str, float] | None  # CHES internal dissent: economy, social, eu, immigration (0-10)
    source: str
    scores: dict[str, float]            # sub-axis key -> [-1, 1]
    laws: dict[str, str]                # law group key -> option key, explicit only
    unknown: tuple[str, ...] = ()       # sub-axes with no known position (filled with the average)
    color: str | None = None            # display colour, e.g. on the Development strip


@dataclass(frozen=True)
class Enforcement:
    level: float        # 0..1: how fully the law on paper is applied in practice
    fallback: str       # option that describes what happens where it isn't applied
    note: str = ""
    source: str = ""


@dataclass(frozen=True)
class Baseline:
    country: str
    laws: dict[str, str]  # law group key -> current option key
    parties: tuple[Party, ...] = ()
    # Laws part of the way between two options on paper: group -> (next option, share 0..1),
    # e.g. Brazil's 44-hour week is 48 hours, 50% of the way towards 40.
    progress: dict[str, tuple[str, float]] = field(default_factory=dict)
    # Laws only partly applied in practice (e.g. labour law where most work is informal).
    enforcement: dict[str, Enforcement] = field(default_factory=dict)

    def status_quo(self, group: str) -> list[tuple[str, float]]:
        """
        The law as it really stands, as weights over options summing to 1: the
        option on paper (shared with the next one if it's part of the way
        there), and the fallback option for the part that isn't enforced.
        """
        weights = {self.laws[group]: 1.0}
        if group in self.progress:
            towards, share = self.progress[group]
            weights = {self.laws[group]: 1 - share, towards: share}
        if group in self.enforcement:
            e = self.enforcement[group]
            weights = {k: v * e.level for k, v in weights.items()}
            weights[e.fallback] = weights.get(e.fallback, 0.0) + 1 - e.level
        return [(k, v) for k, v in weights.items() if v > 1e-9]

    def fully_in_force(self, group: str, option: str) -> bool:
        """Whether the law already is exactly this option, on paper and in practice."""
        return self.status_quo(group) == [(option, 1.0)]


def load_baseline(name_or_path: str = DEFAULT_COUNTRY) -> Baseline:
    """Load a baseline by country name (baselines/<name>.json) or file path."""
    path = Path(name_or_path)
    if not path.suffix:
        path = BASELINE_DIR / f"{name_or_path.lower()}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    laws = data["laws"]
    for group in LAW_GROUPS:
        if group.key not in laws:
            raise ValueError(f"{path}: missing law group {group.key!r}")
        group.option(laws[group.key])  # raises if the option doesn't exist

    parties = []
    raw = data.get("parties", [])
    # Axes left null (no known position) get the vote-weighted average of the
    # parties that have one, so they don't pull a party in any direction.
    average = {}
    for k in SUB_AXIS_KEYS:
        known = [(p.get("votes", 0), p["scores"][k]) for p in raw
                 if p.get("votes") and p["scores"].get(k) is not None]
        total = sum(v for v, _ in known)
        average[k] = round(sum(v * s for v, s in known) / total, 3) if total else 0.0
    for p in raw:
        if set(p["scores"]) != set(SUB_AXIS_KEYS):
            raise ValueError(f"{path}: {p['abbreviation']} scores don't match the sub-axes")
        for name in p.get("ideologies", ()):
            find_ideology(name)  # raises if the label isn't in the catalogue
        for group_key, option_key in p.get("laws", {}).items():
            LAW_GROUP_BY_KEY[group_key].option(option_key)
        scores = {k: average[k] if v is None else v for k, v in p["scores"].items()}
        unknown = tuple(k for k, v in p["scores"].items() if v is None)
        parties.append(Party(p["abbreviation"], p["name"], p["position"],
                             tuple(p.get("ideologies", ())), p["seats"], p.get("votes", 0),
                             p["confidence"], p.get("cohesion"), p.get("dissent"), p["source"], scores,
                             p.get("laws", {}), unknown, p.get("color")))
    progress = {}
    for group_key, p in data.get("progress", {}).items():
        LAW_GROUP_BY_KEY[group_key].option(p["towards"])
        assert 0 < p["share"] < 1, f"{path}: progress share for {group_key} must be in (0, 1)"
        progress[group_key] = (p["towards"], p["share"])
    enforcement = {}
    for group_key, e in data.get("enforcement", {}).items():
        LAW_GROUP_BY_KEY[group_key].option(e["fallback"])
        assert 0 <= e["level"] < 1, f"{path}: enforcement level for {group_key} must be in [0, 1)"
        enforcement[group_key] = Enforcement(e["level"], e["fallback"], e.get("note", ""), e.get("source", ""))
    return Baseline(data["country"], laws, tuple(parties), progress, enforcement)


@dataclass(frozen=True)
class Move:
    group: str              # law group key
    target: str             # option key the bill moves towards
    strength: float = 1.0   # 1.0 = full switch, 0.2 = 20% of the way


@dataclass(frozen=True)
class Bill:
    title: str
    moves: tuple[Move, ...]
    countries: tuple[str, ...] = ()  # Baseline.country names it applies to; empty = every country
    # For real bills: summary, what it changes in the app, pros, cons, practical
    # examples, the real vote and sources (see REAL_BILLS). None for examples.
    details: dict | None = None

    def __post_init__(self) -> None:
        for m in self.moves:
            LAW_GROUP_BY_KEY[m.group].option(m.target)
            assert 0 < m.strength <= 1, f"{self.title}: strength out of range"


EU_MEMBERS = ("Portugal", "Spain", "Germany", "France", "Italy", "Czechia")


def bill(title: str, *moves: tuple, countries: tuple[str, ...] = (), details: dict | None = None) -> Bill:
    return Bill(title, tuple(Move(*m) for m in moves), countries, details)


def bills_for(baseline: Baseline) -> list[Bill]:
    """
    The example bills that make sense against this country's current law:
    those meant for it, minus any that would "move" a topic to the option
    already in force (e.g. reintroducing conscription where it exists).
    """
    return [b for b in EXAMPLE_BILLS
            if (not b.countries or baseline.country in b.countries)
            and not all(baseline.fully_in_force(m.group, m.target) for m in b.moves)]


# Example bills. Each must move away from current law in every country it
# applies to (tests/test_catalogue.py).
EXAMPLE_BILLS: list[Bill] = [
    bill("Introduce a Universal Basic Income",
         ("welfare", "universal_basic_income")),
    bill("Reintroduce compulsory military service",
         ("army_model", "mass_conscription")),
    bill("Healthcare vouchers: let patients opt out to private insurers",
         ("health_system", "private_health_insurance", 0.3)),
    bill("Housing package: end rent caps, liberalize zoning, flatter taxes",
         ("housing_policy", "zoning_liberalization"),
         ("taxation", "proportional_taxation", 0.5), countries=("Portugal", "Spain", "Germany", "France")),
    bill("Create a regulated cannabis market",
         ("drug_policy", "regulated_legal_market")),
    bill("Cut immigration quotas by half",
         ("migration", "closed_borders", 0.5)),
    bill("Back deeper EU fiscal and defence integration",
         ("supranational_integration", "federal_union", 0.5), countries=EU_MEMBERS),
    bill("Build the country's first nuclear power plant",
         ("energy_mix", "nuclear_and_renewables"), countries=("Portugal", "Peru")),
    bill("Legalise same-sex marriage",
         ("lgbt_rights", "marriage_equality"), countries=("Italy", "Czechia", "Peru")),
    bill("Let same-sex couples adopt children",
         ("lgbt_rights", "marriage_and_adoption", 0.5), countries=("Italy", "Czechia")),
    # Live debates in Peru.
    bill("Recognise same-sex civil unions",
         ("lgbt_rights", "civil_unions"), countries=("Peru",)),
    bill("Allow abortion in cases of rape",
         ("abortion", "legal_early_term", 0.4), countries=("Peru",)),
    bill("Withdraw from the Inter-American Court of Human Rights",
         ("supranational_integration", "full_independence", 0.5), countries=("Peru",)),
    bill("Lift the moratorium on genetically modified crops",
         ("genetic_engineering", "case_by_case_approval"), countries=("Peru",)),
    # Spain.
    bill("Replace the monarchy with a parliamentary republic",
         ("governance_principles", "parliamentary_republic"), countries=("Spain",)),
    bill("Turn the State of Autonomies into a federal state",
         ("territorial_organization", "federal_state"), countries=("Spain",)),
    bill("Repeal the offences of insulting religious feelings and the Crown",
         ("hate_speech_laws", "incitement_to_hatred_banned"), countries=("Spain",)),
    # Enforcement: the law already says this; the bill makes it apply in practice.
    bill("Labour inspection drive to bring informal jobs under labour law",
         ("labor_rights", "worker_protections", 0.2), countries=("Peru",)),
    # Brazil.
    bill("Legalise abortion up to 12 weeks",
         ("abortion", "legal_early_term"), countries=("Brazil",)),
    bill("End compulsory military service",
         ("army_model", "professional_army"), countries=("Brazil",)),
    bill("Demilitarise the state military police",
         ("policing", "local_police"), countries=("Brazil",)),
    # Germany and Italy.
    bill("Bring back nuclear power",
         ("energy_mix", "nuclear_and_renewables"), countries=("Germany", "Italy")),
    # France.
    bill("Legalise assisted dying for the terminally ill",
         ("assisted_dying", "terminal_illness_only"), countries=("France",)),
    # Italy.
    bill("Citizenship for children who complete school here (ius scholae)",
         ("citizenship", "conditional_birthright"), countries=("Italy",)),
    # Czechia.
    bill("Adopt the euro",
         ("supranational_integration", "federal_union", 0.3), countries=("Czechia",)),
    # United States.
    bill("Medicare for All: single-payer public health insurance",
         ("health_system", "public_health_insurance"), countries=("United States",)),
    bill("Abolish the federal death penalty",
         ("capital_punishment", "abolished"), countries=("United States",)),
    bill("Rejoin the Paris Agreement and price carbon",
         ("climate_policy", "carbon_pricing"), countries=("United States",)),
]


# Real bills, with the details shown in the bill inbox. Moves are a judgement
# call: they say how far each topic would shift if the bill were applied in
# full; non-binding resolutions get small moves.
REAL_BILLS: list[Bill] = [
    bill("Cut the extra cost of living on the islands (Azores and Madeira)",
         ("welfare", "expanded_welfare_state", 0.1),
         ("territorial_organization", "regionalised_state", 0.25),
         countries=("Portugal",),
         details={
             "reference": "Projeto de Resolução n.º 1248/XVII/2.ª, Juntos pelo Povo (JPP), 17 September 2026",
             "summary": (
                 "A non-binding resolution recommending that the Government compensate the structural extra cost "
                 "of shipping and supplying goods to the Azores and Madeira; push the EU to create a 'POSEI "
                 "Transportes' fund in the 2028-2034 budget; update these funds as costs rise; make sure the "
                 "support lowers consumer prices; and give extra help to 'double islands' such as Porto Santo."),
             "changes": (
                 "Modelled as two small moves: Welfare 10% of the way towards an expanded welfare state "
                 "(cost-of-living compensation for island residents) and Territorial organisation 25% of the way "
                 "towards a regionalised state (more weight to regional needs). Because it only recommends, the "
                 "moves are small, so most avatars abstain; left-wing and regionalist avatars lean towards YES. "
                 "Regional self-interest (an island party voting for its islands) isn't captured by the sliders."),
             "pros": [
                 "Islands pay more for food, energy and goods because almost everything arrives by sea or air; "
                 "the EU's 2026 islands strategy finds island transport costs can be up to 300% higher.",
                 "The Constitution (articles 81(e) and 229) makes correcting the costs of insularity a national duty.",
                 "Combines national money with EU funds (POSEI) and asks for allocations to follow real costs.",
                 "Asks for conditions so that savings reach shop prices, not only importers' margins.",
                 "Recognises double insularity (Porto Santo), which current schemes ignore.",
             ],
             "cons": [
                 "Non-binding: it only recommends; nothing changes until the Government and the EU act.",
                 "No cost estimate or funding source; transport subsidies can become expensive and permanent.",
                 "Subsidies can end up with shipping firms and importers instead of lowering prices, and passing "
                 "savings on is hard to verify.",
                 "Mainland regions with their own disadvantages (the interior) get nothing comparable.",
                 "Depends on negotiating the EU's 2028-2034 budget, where many regions compete for funds.",
             ],
             "examples": [
                 "A family in Funchal paying more for imported milk, pasta or building materials because of "
                 "shipping would see part of that extra cost covered.",
                 "A shop in Porto Santo, whose goods go first to Madeira and then on a second ship, would get extra "
                 "compensation for the second leg.",
                 "An Azorean farmer importing animal feed would benefit from a POSEI that also covers transport, "
                 "not only farm supplies.",
             ],
             "real_vote": {
                 "result": "approved", "date": "2026-09-25",
                 "YES": ["JPP", "L", "PCP", "PAN"],
                 "ABSTAIN": ["PPD/PSD", "CH", "PS", "IL", "CDS-PP", "BE"],
                 "NO": [],
             },
             # The topic moves model the direction; the size is far smaller: transport aid for
             # ~500,000 islanders, partly EU-funded (POSEI's supply scheme is ~EUR 20M/year).
             "cost_gdp": 0.02,
             "sources": [
                 "https://www.dnoticias.pt/2026/9/25/506754-assembleia-aprova-proposta-do-jpp-para-reduzir-os-custos-da-insularidade/",
                 "https://diariodarepublica.pt/dr/detalhe/resolucao-assembleia-legislativa-regiao-autonoma-madeira/14-2026-1080123527",
                 "https://ec.europa.eu/regional_policy/whats-new/panorama/2026/06/10-06-2026-a-turning-tide-for-europe-s-islands_en",
             ],
         }),
    bill("Tighten the Nationality Law: longer residence before citizenship",
         ("citizenship", "restrictive_naturalisation", 0.5),
         countries=("Portugal",),
         details={
             "reference": "Proposta de Lei n.º 1/XVII (Government), final global vote 28 October 2025",
             "summary": (
                 "Raises the legal residence needed to apply for Portuguese citizenship from 5 to 10 years (7 for "
                 "citizens of the EU and Portuguese-speaking countries), makes birthright citizenship for children "
                 "of foreigners depend on longer parental residence, and adds tests of language, culture and civic "
                 "values. The Constitutional Court later struck down some provisions and a revised text was passed "
                 "in April 2026."),
             "changes": (
                 "Modelled as Citizenship moving halfway from conditional birthright towards restrictive "
                 "naturalisation: citizenship stays open, but takes much longer."),
             "pros": [
                 "Brings Portugal closer to the EU norm, where 10 years of residence is common.",
                 "Citizenship would follow lasting ties to the country rather than a short stay.",
             ],
             "cons": [
                 "Long-term residents who work and pay taxes wait twice as long for full rights, such as voting.",
                 "Parts were found unconstitutional, so the law had to be voted again.",
             ],
             "examples": [
                 "A Brazilian nurse living in Lisbon since 2021 could have applied in 2026; now she waits until 2028.",
             ],
             "real_vote": {
                 "result": "approved", "date": "2025-10-28",
                 "YES": ["PPD/PSD", "CH", "IL", "CDS-PP", "JPP"],
                 "ABSTAIN": [],
                 "NO": ["PS", "L", "PCP", "BE", "PAN"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://www.jornaldenegocios.pt/economia/detalhe/psd-chega-il-e-cds-aprovam-revisao-da-lei-da-nacionalidade-em-votacao-final-global",
                 "https://www.dn.pt/politica/hoje-portugal-fica-mais-portugal-nova-lei-da-nacionalidade-aprovada-no-parlamento",
             ],
         }),
    bill("New Foreigners Law: limit work-seeker visas and family reunification",
         ("migration", "restrictive_quotas", 0.3),
         countries=("Portugal",),
         details={
             "reference": "Lei de Estrangeiros (Government proposal, revised after the Constitutional Court), final global vote 30 September 2025",
             "summary": (
                 "Ends the job-seeker visa except for highly qualified workers, and lets immigrants bring family "
                 "only after two years of legal residence and proof of a shared life with the spouse."),
             "changes": "Modelled as Migration moving 30% of the way from migration controls towards restrictive quotas.",
             "pros": [
                 "Gives the immigration agency (AIMA) time to clear a backlog of hundreds of thousands of cases.",
                 "Favours immigrants who arrive with a job or skills the economy lacks.",
             ],
             "cons": [
                 "Separates families for years; the Constitutional Court had rejected a stricter first version.",
                 "Sectors such as farming, construction and tourism rely on immigrant workers.",
             ],
             "examples": [
                 "A worker from Nepal employed in Alentejo farms must wait two years before his wife can join him.",
             ],
             "real_vote": {
                 "result": "approved", "date": "2025-09-30",
                 "YES": ["PPD/PSD", "CH", "IL", "CDS-PP", "JPP"],
                 "ABSTAIN": [],
                 "NO": ["PS", "L", "PCP", "BE", "PAN"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://www.rtp.pt/noticias/pais/lei-de-estrangeiros-aprovada-no-parlamento_e1687203",
                 "https://www.sabado.pt/portugal/detalhe/chega-e-psd-chegam-a-acordo-para-aprovar-lei-dos-estrangeiros",
             ],
         }),
    bill("Ban face coverings such as the burqa in public spaces",
         ("citizenship", "cultural_exclusion", 0.15),
         countries=("Portugal",),
         details={
             "reference": "Projeto de Lei (Chega), vote on the general principles 17 October 2025",
             "summary": (
                 "Bans clothing that hides the face, such as the burqa and niqab, in public spaces, with fines and "
                 "exceptions for health, safety, weather and religious places. Approved in general in October 2025 "
                 "and in the final vote in July 2026."),
             "changes": (
                 "Modelled as a small move (15%) of Citizenship towards cultural exclusion: "
                 "the state restricts a religious and cultural practice in public."),
             "pros": [
                 "Supporters see it as protecting women's freedom and public security (identifying people).",
                 "Similar bans exist in France, Belgium, Denmark and Austria, upheld by the European Court of Human Rights.",
             ],
             "cons": [
                 "Very few women in Portugal wear a burqa; critics call it a symbolic law against Muslims.",
                 "Limits freedom of religion and of dress, and may keep the women concerned at home.",
             ],
             "examples": ["A tourist wearing a niqab on a street in Lisbon could be fined."],
             "real_vote": {
                 "result": "approved", "date": "2025-10-17",
                 "YES": ["PPD/PSD", "CH", "IL", "CDS-PP"],
                 "ABSTAIN": ["PAN", "JPP"],
                 "NO": ["PS", "L", "PCP", "BE"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://www.rtp.pt/noticias/politica/parlamento-aprova-proibicao-de-burcas-em-espacos-publicos_n1691857",
                 "https://www.theportugalnews.com/news/2025-10-17/portugal-approves-burqa-ban/903893",
             ],
         }),
    bill("Consider an extraordinary regularisation of about 500,000 undocumented migrants",
         ("migration", "liberal_migration", 0.3),
         countries=("Spain",),
         details={
             "reference": "Iniciativa Legislativa Popular (over 600,000 signatures), taken into consideration 9 April 2024",
             "summary": (
                 "A citizens' initiative asking for a one-off regularisation of foreigners living in Spain before "
                 "November 2021. The vote only allowed the debate to start; the bill has since stalled in committee."),
             "changes": "Modelled as Migration moving 30% of the way from migration controls towards liberal migration.",
             "pros": [
                 "Brings hundreds of thousands of people into the formal economy, paying taxes and social security.",
                 "Backed by the Catholic Church, unions and employers.",
             ],
             "cons": [
                 "Critics fear a pull effect that encourages more irregular migration.",
                 "Rewards irregular entry over people who wait in the legal process.",
             ],
             "examples": ["A Colombian care worker paid cash since 2020 could get a contract and social security."],
             "real_vote": {
                 "result": "approved", "date": "2024-04-09",
                 "YES": ["PP", "PSOE", "Sumar", "ERC", "Junts", "EH Bildu", "PNV", "IU", "Podemos", "BNG", "CC", "UPN"],
                 "ABSTAIN": [],
                 "NO": ["Vox"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://rtvc.es/todo-el-congreso-menos-vox-apoya-tramitar-la-regularizacion-de-extranjeros/",
                 "https://www.elsaltodiario.com/migracion/ilp-regularizacion-personas-migrantes-entra-congreso-mayoritario-grupo",
             ],
         }),
    bill("Enshrine the right to abortion in the Constitution",
         ("abortion", "legal_on_request", 0.2),
         countries=("Spain",),
         details={
             "reference": "Proyecto de reforma del artículo 43 de la Constitución, vote on PP and Vox amendments to reject it, 30 April 2026",
             "summary": (
                 "A constitutional reform adding to article 43 that the state guarantees women's right to "
                 "voluntary termination of pregnancy. PP and Vox asked to send it back; their amendments failed "
                 "177 to 171. Final approval needs three fifths of both chambers, which the government lacks."),
             "changes": (
                 "Abortion is already legal on request up to 14 weeks; the reform protects it from future repeal. "
                 "Modelled as a small move (20%) towards legal on request."),
             "pros": [
                 "A future majority couldn't restrict abortion with an ordinary law.",
                 "France enshrined abortion in its constitution in 2024.",
             ],
             "cons": [
                 "Has no chance of the three-fifths majority, so critics call it a symbolic gesture.",
                 "Opponents say the protection of unborn life should weigh in the constitution too.",
             ],
             "examples": ["A future government could not reduce the 14-week limit without a constitutional majority."],
             "real_vote": {
                 "result": "approved", "date": "2026-04-30",
                 "YES": ["PSOE", "Sumar", "ERC", "Junts", "EH Bildu", "PNV", "IU", "Podemos", "BNG"],
                 "ABSTAIN": [],
                 "NO": ["PP", "Vox", "UPN"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://www.elsaltodiario.com/derechos-reproductivos/congreso-rechaza-enmiendas-totalidad-pp-vox-incluir-aborto-constitucion",
                 "https://www.eldiario.es/sociedad/pp-vox-acusan-gobierno-fraude-ley-reforma-incluir-aborto-constitucion_1_13184369.html",
             ],
         }),
    bill("Cut the standard working week from 40 to 37.5 hours",
         ("working_hours", "37_5_hour_week"),
         countries=("Spain",),
         details={
             "reference": "Proyecto de Ley de reducción de la jornada laboral (Government), amendments to reject it voted 10 September 2025",
             "summary": (
                 "Cuts the maximum ordinary working week from 40 to 37.5 hours without loss of pay, and requires "
                 "digital time records. PP, Vox and Junts proposed rejecting it outright; their amendments passed "
                 "178 to 170, so the bill was dropped."),
             "changes": "Modelled as Working hours switching from a 40-hour week to a 37.5-hour week.",
             "pros": [
                 "About 12 million workers would gain two and a half free hours a week with the same pay.",
                 "Spain's productivity per hour is below the EU average; shorter weeks can push it up.",
             ],
             "cons": [
                 "Small firms, shops and farms fear higher costs, as the cut applies across the board.",
                 "Junts wanted it negotiated by sector and region instead of a single national rule.",
             ],
             "examples": ["A shop assistant on 40 hours would work 37.5 for the same salary."],
             "real_vote": {
                 "result": "rejected", "date": "2025-09-10",
                 "YES": ["PSOE", "Sumar", "ERC", "EH Bildu", "PNV", "IU", "Podemos", "BNG"],
                 "ABSTAIN": [],
                 "NO": ["PP", "Vox", "Junts", "UPN"],
             },
             "cost_gdp": 0.0,
             "sources": [
                 "https://www.elsaltodiario.com/reduccion-jornada/congreso-rechaza-reduccion-jornada-laboral-diaz-promete-volver-intentarlo",
                 "https://www.congreso.es/enmiendas/comisiones/15_372_121_000058/1-3_enmiendas_totalidad_devolucion.pdf",
             ],
         }),
]
EXAMPLE_BILLS = REAL_BILLS + EXAMPLE_BILLS

