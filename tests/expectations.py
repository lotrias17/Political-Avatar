"""
Expected outcomes the model should reproduce. These encode judgement calls
(see the report in the conversation that created them), not measured truth:
change them only with a reason.
"""

# Ideology -> parliamentary parties (Portugal) acceptable as its best match.
# Ambiguous single-issue ideologies are left out.
IDEOLOGY_TOP_PARTY = {
    "Marxism-Leninism": {"PCP"},
    "Maoism": {"PCP"},
    "Trotskyism": {"BE", "PCP"},
    "Communism": {"PCP"},
    "Marxism": {"PCP", "BE"},
    "Anarcho-communism": {"BE", "L"},
    "Libertarian socialism": {"BE", "L"},
    # PAN, PCP, L and BE are within 0.01 of each other here.
    "Democratic socialism": {"BE", "PCP", "L", "PAN"},
    "Eco-socialism": {"BE", "L", "PAN"},
    "Socialism": {"PCP", "BE", "PS"},
    "Left-wing populism": {"BE", "PCP"},
    "Labourism": {"PS", "PCP"},
    "Social democracy": {"PS"},
    "Keynesianism": {"PS", "PCP", "JPP"},  # economics-only ideology; JPP is the moderate econ-left party
    "Progressivism": {"L", "BE", "PAN", "PS"},
    "Social liberalism": {"PS", "L", "IL"},
    "Third Way": {"PS"},
    "Liberalism": {"IL"},
    "Classical liberalism": {"IL"},
    "Economic liberalism": {"IL"},
    "Neoliberalism": {"IL"},
    "Cultural liberalism": {"L", "IL", "PAN"},
    "Libertarianism": {"IL"},
    "Anarcho-capitalism": {"IL"},
    "Centrism": {"PPD/PSD", "PS", "JPP"},  # JPP is labelled catch-all (= Centrism)
    "European federalism": {"L", "PS", "IL"},
    "Humanism": {"PS", "L", "PAN"},
    "Universalism": {"L", "PS", "BE", "PAN"},
    "Liberal conservatism": {"PPD/PSD"},
    "Christian democracy": {"CDS-PP", "PPD/PSD"},
    "Conservatism": {"CDS-PP", "PPD/PSD", "CH"},
    "Social conservatism": {"CDS-PP", "CH"},
    "Fiscal conservatism": {"IL", "PPD/PSD"},
    "Green conservatism": {"PPD/PSD", "CDS-PP"},
    "Monarchism": {"CDS-PP", "CH"},
    "Traditionalist conservatism": {"CH", "CDS-PP"},
    "National conservatism": {"CH"},
    "Nationalism": {"CH"},
    "Right-wing populism": {"CH"},
    "Monoculturalism": {"CH"},
    "Religious fundamentalism": {"CDS-PP", "CH"},
    "Fascism": {"CH"},
    "Green politics": {"L", "PAN"},
    "Environmentalism": {"PAN", "L", "BE", "PS"},  # climate-only ideology; these four are within ~1%
    "Ecologism": {"PAN", "L"},
    "Degrowth": {"PAN", "L", "BE"},
    "Green liberalism": {"L", "PAN", "IL"},
    "Eco-capitalism": {"IL", "PPD/PSD"},
    "Animal rights": {"PAN"},
    "Biocentrism": {"PAN"},
    "Pacifism": {"PAN", "BE", "PCP", "L"},
    "Inclusive democracy": {"L", "PAN", "BE"},
    "Anti-austerity": {"PCP", "BE"},
}

# Ideology -> {law group: acceptable options for its inferred position}.
IDEOLOGY_LAWS = {
    "Social democracy": {"economic_system": {"mixed_economy", "interventionism"},
                         "distribution_of_power": {"universal_suffrage"},
                         "migration": {"liberal_migration", "migration_controls"},
                         "health_system": {"public_health_insurance"}},
    "Liberalism": {"distribution_of_power": {"universal_suffrage"},
                   "free_speech": {"protected_speech"}},
    "Economic liberalism": {"economic_system": {"laissez_faire", "social_market_economy"},
                            "health_system": {"private_health_insurance", "charitable_health_system"}},
    "Conservatism": {"distribution_of_power": {"universal_suffrage"},
                     "lgbt_rights": {"no_recognition", "civil_unions"}},
    "Social conservatism": {"lgbt_rights": {"no_recognition", "civil_unions"},
                            "distribution_of_power": {"universal_suffrage"}},
    "Christian democracy": {"economic_system": {"social_market_economy", "interventionism"}},
    "Democratic socialism": {"economic_system": {"mixed_economy", "cooperative_ownership"},
                             "distribution_of_power": {"universal_suffrage"}},
    "Labourism": {"economic_system": {"mixed_economy", "interventionism"}},
    "Marxism-Leninism": {"distribution_of_power": {"single_party_state"},
                         "economic_system": {"command_economy"}},
    "Fascism": {"distribution_of_power": {"single_party_state"},
                "free_speech": {"outlawed_dissent"}},
    "Right-wing populism": {"migration": {"closed_borders", "restrictive_quotas"},
                            "distribution_of_power": {"universal_suffrage", "autocracy"}},
    "Libertarianism": {"free_speech": {"protected_speech"},
                       "drug_policy": {"regulated_legal_market"}},
}

# Compass quadrant signs (economic, social) expected for clear-cut ideologies.
IDEOLOGY_COMPASS = {
    "Social democracy": ("-", "-"), "Progressivism": ("-", "-"), "Green politics": ("-", "-"),
    "Libertarian socialism": ("-", "-"), "Marxism-Leninism": ("-", "+"),
    "Libertarianism": ("+", "-"), "Classical liberalism": ("+", "-"),
    "Conservatism": ("+", "+"), "National conservatism": ("+", "+"), "Fascism": (None, "+"),
}

# Seated party -> {law group: acceptable options} for its inferred avatar.
# Sanity checks on the party data, not claims about exact party programmes.
PARTY_LAWS = {
    "PPD/PSD": {"governance_principles": {"presidential_republic", "parliamentary_republic"},
                "supranational_integration": {"union_membership"},
                "capital_punishment": {"abolished"},
                "welfare": {"old_age_pension"},
                "free_speech": {"protected_speech"}},
    "PS": {"economic_system": {"mixed_economy", "interventionism"},
           "health_system": {"public_health_insurance"},
           "welfare": {"old_age_pension", "expanded_welfare_state"},
           "lgbt_rights": {"marriage_equality"}},
    "IL": {"economic_system": {"laissez_faire", "social_market_economy"},
           "labor_rights": {"regulatory_bodies", "worker_protections"},
           "free_speech": {"protected_speech"}},
    "CH": {"migration": {"closed_borders", "restrictive_quotas"},
           "distribution_of_power": {"universal_suffrage"}},
    "PCP": {"distribution_of_power": {"universal_suffrage"},
            "health_system": {"public_health_insurance"}},
    "BE": {"lgbt_rights": {"marriage_equality"}, "distribution_of_power": {"universal_suffrage"}},
    "PAN": {"animal_welfare": {"strong_animal_rights"}},
}

# Bill title prefix -> {party: expected vote}, for clear-cut cases only.
PARTY_VOTES = {
    "Cut immigration quotas": {"CH": "YES", "BE": "NO", "L": "NO", "PS": "NO"},
    "Healthcare vouchers": {"IL": "YES", "PCP": "NO", "BE": "NO"},
    "Create a regulated cannabis market": {"BE": "YES", "CH": "NO"},
    "Reintroduce compulsory military service": {"BE": "NO", "L": "NO"},
}
