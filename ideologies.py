"""
Catalogue of political ideologies, grouped into families.

Each ideology is a point on the sub-axes (see axes.py) and, where the ideology
clearly implies one, a set of defining laws (see laws.py). It is used for:
- onboarding: a new user picks a family, then an ideology, instead of taking
  the full quiz;
- "closest ideologies": the catalogue entries nearest to the user;
- party labels: every ideology a party lists in baselines/*.json must exist
  here (by name or alias), so labels and positions share one vocabulary.

An ideology is written as broad-axis values (copied to every sub-axis of
that axis) plus sub-axis overrides where it is distinctive. Single-issue or
cross-cutting ideologies leave the axes they don't speak to at 0. Positions are
hand-placed from each ideology's standard definition, not measured.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from axes import SUB_AXIS_KEYS
from laws import LAW_GROUP_BY_KEY


@dataclass(frozen=True)
class Ideology:
    name: str
    family: str
    # One value per group in IDEOLOGY_AXES order. The technology group was
    # added later: when it's missing it comes from TECH_LEAN below.
    broad: tuple[float, ...]
    overrides: dict[str, float] = field(default_factory=dict)   # sub-axis -> value
    laws: dict[str, str] = field(default_factory=dict)          # group -> option it endorses
    aliases: tuple[str, ...] = ()

    def full_broad(self) -> tuple[float, ...]:
        if len(self.broad) == len(IDEOLOGY_AXES):
            return self.broad
        return self.broad + (TECH_LEAN.get(self.name, 0.0),)

    def scores(self) -> dict[str, float]:
        result = {}
        for sub_axes, value in zip(IDEOLOGY_AXES, self.full_broad()):
            for key in sub_axes:
                result[key] = self.overrides.get(key, value)
        return result


# The sub-axes each value of Ideology.broad is copied to. Ideologies were
# written when environment and technology were separate axes, so they keep
# separate values here even though axes.py merges them into Development.
IDEOLOGY_AXES: list[tuple[str, ...]] = [
    ("regulation", "fiscal", "welfare", "ownership"),
    ("law_order", "speech", "democracy", "territory"),
    ("gender", "religion", "morality", "nationhood"),
    ("migration", "sovereignty", "trade", "defence"),
    ("climate", "conservation"),
    ("ai", "biotech", "innovation"),
]


FAR_LEFT = "Communism"
LEFT = "Socialism"
CENTRE_LEFT = "Social Democracy"
LIBERAL = "Liberalism"
RIGHT = "Conservatism"
NATIONALIST = "Nationalism"
GREEN = "Greens"
CROSS = "Other"

# Display colour of each family (conventional party-family colours).
FAMILY_COLORS = {
    "Communism": "#b71c1c", "Socialism": "#e53935", "Social Democracy": "#ec407a", "Liberalism": "#f9a825",
    "Conservatism": "#1e88e5", "Nationalism": "#283593", "Greens": "#43a047", "Other": "#78909c",
}

FAMILIES = [FAR_LEFT, LEFT, CENTRE_LEFT, LIBERAL, RIGHT, NATIONALIST, GREEN, CROSS]

I = Ideology

IDEOLOGIES: list[Ideology] = [
    # Communist & revolutionary left
    I("Marxism-Leninism", FAR_LEFT, (-1.0, 0.8, -0.2, 0.3, 0.0),
      {"religion": -1.0, "speech": 0.9, "democracy": 1.0, "trade": 0.6, "sovereignty": 0.7, "defence": 0.3},
      {"economic_system": "command_economy", "distribution_of_power": "single_party_state",
       "church_and_state": "state_atheism", "governance_principles": "council_republic"}),
    I("Maoism", FAR_LEFT, (-1.0, 0.9, -0.1, 0.6, 0.0),
      {"religion": -1.0, "speech": 1.0, "democracy": 1.0, "sovereignty": 0.9, "trade": 0.8},
      {"economic_system": "command_economy", "land_reform": "collectivized_agriculture",
       "distribution_of_power": "single_party_state", "governance_principles": "council_republic"}),
    I("Trotskyism", FAR_LEFT, (-1.0, -0.2, -0.8, -0.6, -0.4),
      {"sovereignty": 0.5, "trade": 0.5, "migration": -1.0, "defence": -0.8},
      {"economic_system": "command_economy"}),
    I("Communism", FAR_LEFT, (-1.0, 0.3, -0.5, -0.2, -0.2), {"religion": -0.9},
      {"economic_system": "command_economy"}),
    I("Marxism", FAR_LEFT, (-0.9, 0.2, -0.5, -0.3, -0.2), {"religion": -0.8}),
    I("Anarcho-communism", FAR_LEFT, (-1.0, -1.0, -0.9, -0.9, -0.6), {},
      {"economic_system": "cooperative_ownership", "distribution_of_power": "direct_democracy",
       "policing": "no_police"}, ("Anarchism",)),

    # Socialist left
    I("Libertarian socialism", LEFT, (-0.9, -0.9, -0.8, -0.7, -0.6), {"defence": -0.9},
      {"economic_system": "cooperative_ownership"}),
    I("Democratic socialism", LEFT, (-0.8, -0.3, -0.6, -0.4, -0.6), {"trade": 0.2, "defence": -0.5}),
    I("Eco-socialism", LEFT, (-0.8, -0.4, -0.7, -0.5, -0.9), {"defence": -0.6, "trade": 0.3},
      {"energy_mix": "renewables_only", "climate_policy": "decarbonization_mandates"}),
    I("Socialism", LEFT, (-0.8, -0.2, -0.5, -0.3, -0.4)),
    I("Left-wing populism", LEFT, (-0.7, 0.0, -0.4, 0.1, -0.3), {"democracy": -0.5, "trade": 0.5}),
    I("Labourism", LEFT, (-0.6, -0.1, -0.2, -0.1, -0.2), {"regulation": -0.8},
      {"labor_rights": "worker_protections"}),

    # Social democratic & progressive
    I("Social democracy", CENTRE_LEFT, (-0.5, -0.2, -0.5, -0.4, -0.5), {"trade": -0.2, "defence": -0.2},
      {"health_system": "public_health_insurance", "taxation": "graduated_taxation"}),
    I("Keynesianism", CENTRE_LEFT, (-0.4, 0.0, 0.0, 0.0, 0.0),
      {"fiscal": -0.8, "regulation": -0.4, "welfare": -0.4, "ownership": -0.1}),
    I("Progressivism", CENTRE_LEFT, (-0.3, -0.4, -0.9, -0.5, -0.5), {},
      {"lgbt_rights": "marriage_and_adoption", "abortion": "legal_on_request"}),
    I("Social liberalism", CENTRE_LEFT, (0.0, -0.5, -0.6, -0.5, -0.3), {"welfare": -0.3, "democracy": -0.3}),
    I("Third Way", CENTRE_LEFT, (0.2, -0.1, -0.4, -0.5, -0.3), {"trade": -0.7, "welfare": -0.2}),

    # Liberal & centrist
    I("Liberalism", LIBERAL, (0.4, -0.6, -0.5, -0.4, 0.0), {"trade": -0.7, "democracy": -0.2}),
    I("Classical liberalism", LIBERAL, (0.8, -0.6, -0.2, -0.3, 0.3), {"trade": -0.9, "defence": 0.1, "democracy": -0.2},
      {"economic_system": "laissez_faire", "trade_policy": "free_trade"}),
    I("Economic liberalism", LIBERAL, (0.7, 0.0, 0.0, -0.2, 0.3), {"trade": -0.8},
      {"trade_policy": "free_trade"}),
    I("Neoliberalism", LIBERAL, (0.8, 0.1, 0.1, -0.4, 0.4), {"trade": -0.9},
      {"trade_policy": "free_trade"}),
    I("Cultural liberalism", LIBERAL, (0.0, -0.6, -0.8, -0.3, 0.0), {"democracy": -0.3}),
    I("Libertarianism", LIBERAL, (0.9, -0.9, -0.4, -0.2, 0.5), {"trade": -1.0, "morality": -0.8, "defence": 0.0},
      {"economic_system": "laissez_faire", "drug_policy": "regulated_legal_market"}),
    I("Anarcho-capitalism", LIBERAL, (1.0, -1.0, -0.4, -0.4, 0.6), {},
      {"economic_system": "laissez_faire", "welfare": "no_social_security", "policing": "no_police",
       "health_system": "no_health_system"}),
    I("Centrism", LIBERAL, (0.0, 0.0, 0.0, 0.0, 0.0), aliases=("Catch-all", "Radical centrism")),
    I("Europeanism", LIBERAL, (0.0, 0.0, 0.0, 0.0, 0.0), {"sovereignty": -0.8, "trade": -0.4},
      {"supranational_integration": "union_membership"}, ("Pro-Europeanism",)),
    I("European federalism", LIBERAL, (0.0, -0.2, -0.3, -0.8, -0.3), {"sovereignty": -1.0, "defence": 0.2},
      {"supranational_integration": "federal_union"}),
    I("Humanism", LIBERAL, (-0.2, -0.4, -0.5, -0.4, -0.2), {"religion": -0.6}),
    I("Universalism", LIBERAL, (-0.1, -0.3, -0.4, -0.7, -0.2), {"nationhood": -0.9, "migration": -0.6}),
    I("Deliberative democracy", LIBERAL, (0.0, -0.5, 0.0, 0.0, 0.0), {"democracy": -1.0},
      {"distribution_of_power": "direct_democracy"}),
    I("Technocracy", LIBERAL, (0.1, 0.4, -0.2, -0.3, -0.2), {"democracy": 0.8},
      {"distribution_of_power": "technocracy", "governance_principles": "parliamentary_republic"}),

    # Conservative & Christian democratic
    I("Liberal conservatism", RIGHT, (0.5, 0.1, 0.3, -0.2, 0.1),
      {"trade": -0.5, "sovereignty": -0.7, "welfare": 0.2, "climate": -0.2}),
    I("Christian democracy", RIGHT, (0.2, 0.2, 0.5, -0.2, -0.1), {"religion": 0.7, "welfare": -0.2}),
    I("Conservatism", RIGHT, (0.5, 0.4, 0.7, 0.4, 0.4), {"trade": -0.2, "democracy": 0.1}),
    I("Social conservatism", RIGHT, (0.2, 0.4, 0.9, 0.4, 0.2), {"democracy": 0.2},
      {"abortion": "medical_exceptions_only"}),
    I("Fiscal conservatism", RIGHT, (0.6, 0.0, 0.0, 0.0, 0.0), {"fiscal": 1.0}),
    I("Green conservatism", RIGHT, (0.3, 0.2, 0.4, 0.1, -0.6)),
    I("Monarchism", RIGHT, (0.3, 0.5, 0.6, 0.4, 0.0), {"democracy": 0.2},
      {"governance_principles": "monarchy"}),
    I("Agrarianism", RIGHT, (0.2, 0.2, 0.5, 0.4, 0.0), {"trade": 0.6, "conservation": -0.2},
      {"economic_system": "agrarianism"}),
    I("Traditionalist conservatism", RIGHT, (0.3, 0.6, 1.0, 0.5, 0.3), {"religion": 1.0, "democracy": 0.3}),

    # Nationalist & radical right
    I("National conservatism", NATIONALIST, (0.3, 0.6, 0.8, 0.8, 0.4), {"trade": 0.5, "democracy": 0.3}),
    I("Nationalism", NATIONALIST, (0.1, 0.5, 0.5, 0.9, 0.3), {"democracy": 0.3}),
    I("Right-wing populism", NATIONALIST, (0.2, 0.7, 0.7, 0.9, 0.5),
      {"democracy": 0.3, "migration": 1.0, "trade": 0.6}),
    I("Euroscepticism", NATIONALIST, (0.0, 0.0, 0.0, 0.0, 0.0), {"sovereignty": 0.9, "trade": 0.2},
      {"supranational_integration": "full_independence"}, ("Soft Euroscepticism", "Sovereigntism")),
    I("Monoculturalism", NATIONALIST, (0.1, 0.7, 0.8, 1.0, 0.4), {"nationhood": 1.0, "migration": 1.0},
      {"citizenship": "national_supremacy"}),
    I("Religious fundamentalism", NATIONALIST, (0.0, 0.8, 1.0, 0.6, 0.2), {"religion": 1.0},
      {"governance_principles": "theocracy", "church_and_state": "state_religion"}),
    I("Fascism", NATIONALIST, (0.0, 1.0, 0.9, 1.0, 0.5),
      {"ownership": 0.4, "regulation": -0.3, "democracy": 1.0, "speech": 1.0},
      {"distribution_of_power": "single_party_state", "governance_principles": "corporate_state"}),

    # Green & ecologist
    I("Green politics", GREEN, (-0.4, -0.5, -0.6, -0.5, -0.9), {"democracy": -0.4},
      {"energy_mix": "renewables_only"}, ("Green",)),
    I("Environmentalism", GREEN, (0.0, 0.0, 0.0, 0.0, -0.9)),
    I("Ecologism", GREEN, (-0.4, -0.4, -0.5, -0.5, -1.0)),
    I("Degrowth", GREEN, (-0.6, -0.3, -0.5, -0.4, -1.0), {"fiscal": -0.3}),
    I("Green liberalism", GREEN, (0.5, -0.3, -0.3, -0.3, -0.6), {},
      {"climate_policy": "carbon_pricing"}),
    I("Eco-capitalism", GREEN, (0.7, 0.0, 0.0, -0.2, -0.5), {},
      {"climate_policy": "carbon_pricing"}),
    I("Animal rights", GREEN, (0.0, -0.2, -0.5, -0.3, -0.8), {"conservation": -1.0},
      {"animal_welfare": "strong_animal_rights"}),
    I("Biocentrism", GREEN, (-0.3, -0.3, -0.6, -0.4, -1.0)),
    I("Pacifism", GREEN, (0.0, -0.3, -0.3, -0.4, -0.3), {"defence": -1.0},
      {"army_model": "national_militia"}),

    # Cross-cutting & single-issue
    I("Populism", CROSS, (0.0, 0.3, 0.0, 0.3, 0.0), {"democracy": -0.5}),
    I("Regionalism", CROSS, (0.0, -0.2, 0.0, 0.0, 0.0), {"democracy": -0.5, "territory": -0.9},
      {"territorial_organization": "federal_state"}),
    I("Inclusive democracy", CROSS, (-0.5, -0.7, -0.6, -0.5, -0.5), {"democracy": -1.0},
      {"distribution_of_power": "direct_democracy"}),
    I("Pensioners' rights", CROSS, (0.0, 0.0, 0.0, 0.0, 0.0), {"welfare": -0.8, "fiscal": -0.6},
      {"welfare": "social_insurance"}),
    I("Anti-austerity", CROSS, (-0.4, 0.0, 0.0, 0.0, 0.0), {"fiscal": -1.0, "welfare": -0.7}),
    I("Accelerationism", CROSS, (0.3, 0.0, -0.2, -0.2, 0.4, 1.0), {},
      {"technology_regulation": "unregulated_tech"}),
    I("Techno-progressivism", CENTRE_LEFT, (-0.3, -0.4, -0.7, -0.5, -0.3, 0.8)),
    I("Neo-Luddism", CROSS, (-0.2, -0.2, 0.2, 0.0, -0.6, -1.0), {},
      {"technology_regulation": "development_moratorium"}),
]

# Technological lean of the ideologies written before that axis existed
# (-1 = caution, +1 = acceleration). Hand-placed; unlisted = 0.
TECH_LEAN: dict[str, float] = {
    "Marxism-Leninism": 0.3, "Maoism": 0.1, "Trotskyism": 0.1, "Communism": 0.2, "Marxism": 0.2,
    "Anarcho-communism": -0.2, "Libertarian socialism": -0.1, "Eco-socialism": -0.4,
    "Left-wing populism": -0.1, "Labourism": -0.2, "Social democracy": 0.1, "Keynesianism": 0.1,
    "Progressivism": 0.2, "Social liberalism": 0.3, "Third Way": 0.4, "Liberalism": 0.4,
    "Classical liberalism": 0.5, "Economic liberalism": 0.6, "Neoliberalism": 0.6,
    "Cultural liberalism": 0.2, "Libertarianism": 0.8, "Anarcho-capitalism": 0.9,
    "Europeanism": 0.2, "European federalism": 0.3, "Humanism": 0.1, "Universalism": 0.1,
    "Technocracy": 0.8, "Liberal conservatism": 0.2, "Christian democracy": -0.2,
    "Conservatism": -0.1, "Social conservatism": -0.4, "Fiscal conservatism": 0.3,
    "Green conservatism": -0.3, "Monarchism": -0.2, "Agrarianism": -0.4,
    "Traditionalist conservatism": -0.6, "National conservatism": -0.2,
    "Right-wing populism": -0.2, "Monoculturalism": -0.2, "Religious fundamentalism": -0.7,
    "Fascism": 0.3, "Green politics": -0.3, "Environmentalism": -0.2, "Ecologism": -0.5,
    "Degrowth": -0.8, "Green liberalism": 0.3, "Eco-capitalism": 0.6, "Animal rights": -0.3,
    "Biocentrism": -0.6, "Pacifism": -0.1, "Populism": -0.1, "Inclusive democracy": -0.1,
    "Pensioners' rights": -0.2,
}

# The short list shown to users (start from an ideology, closest ideologies):
# broad, widely recognised labels. The full catalogue above stays for party
# labels and the tests.
POPULAR = [
    "Communism", "Democratic socialism", "Left-wing populism", "Social democracy", "Green politics",
    "Progressivism", "Social liberalism", "Centrism", "Liberalism", "Libertarianism", "Christian democracy",
    "Liberal conservatism", "Conservatism", "National conservatism", "Right-wing populism", "Nationalism",
]

IDEOLOGY_BY_NAME: dict[str, Ideology] = {}
for _ideology in IDEOLOGIES:
    for _name in (_ideology.name, *_ideology.aliases):
        IDEOLOGY_BY_NAME[_name.lower()] = _ideology


def find_ideology(name: str) -> Ideology:
    try:
        return IDEOLOGY_BY_NAME[name.lower()]
    except KeyError:
        raise KeyError(f"unknown ideology {name!r}; add it to ideologies.py") from None


def popular() -> list[Ideology]:
    return [i for i in IDEOLOGIES if i.name in POPULAR]


def _check_catalogue() -> None:
    assert all(name in {i.name for i in IDEOLOGIES} for name in POPULAR)
    for i in IDEOLOGIES:
        assert i.family in FAMILIES, i.name
        assert len(i.full_broad()) == len(IDEOLOGY_AXES), i.name
        assert sorted(k for keys in IDEOLOGY_AXES for k in keys) == sorted(SUB_AXIS_KEYS)
        assert all(name in {x.name for x in IDEOLOGIES} for name in TECH_LEAN)
        assert all(-1 <= v <= 1 for v in i.scores().values()), i.name
        for group, option in i.laws.items():
            LAW_GROUP_BY_KEY[group].option(option)


_check_catalogue()
