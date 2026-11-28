"""
Law catalog, modelled on Victoria 3's law groups.

Each law group is a set of mutually exclusive options, e.g. Rights of Women:
Legal Guardianship -> Propertied Women -> Women in the Workplace -> Women's
Suffrage. All vanilla groups and options are included, plus modern options and
groups (flagged `modern=True`) so the avatar can take positions on present-day
issues too.

Each option has an ideal point on a few sub-axes (see axes.py). Positions are
calibrated against today's political spectrum: a user at 0 on a sub-axis is a
present-day centrist, so historical options like Legal Guardianship sit near
the extreme. The avatar's inferred position on a group is the inferable option
closest to the user's sub-axis scores.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class LawOption:
    key: str
    name: str
    position: dict[str, float]  # sub-axis key -> ideal score in [-1, 1]
    modern: bool = False        # not in vanilla Victoria 3
    # False for options the avatar never infers from the sliders but the user
    # can still pick explicitly: only slavery (see ALWAYS_EXPLICIT).
    inferable: bool = True
    # Stance of a non-inferable option the user hasn't rated: -2 for abhorrent
    # options, milder for ones that are merely niche.
    default_stance: float = -2.0
    description: str = ""       # one line, for options whose name isn't self-explanatory
    # Options that take away democratic rights are only inferred when the
    # user's broad Civil axis is at least this authoritarian, so one sub-slider
    # (e.g. liking strong leaders) can't produce "Single-Party State".
    min_civil: float | None = None
    # Same idea for single sub-axes: minimum scores the user must reach (e.g.
    # Theocracy needs religion >= 0.8), otherwise at best Disapprove.
    requires: dict[str, float] = field(default_factory=dict)
    # The opposite: maximum scores (e.g. abolishing the police needs law & order
    # <= -0.9), so an option at one extreme only wins for users at that extreme.
    below: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class LawGroup:
    key: str
    name: str
    category: str
    options: tuple[LawOption, ...]
    modern: bool = False
    # How much each sub-axis counts when matching a user to an option (default
    # 1). The group's main axis stays at 1; secondary ones are lower so they
    # break ties instead of dominating.
    weights: dict[str, float] = field(default_factory=dict)

    def weight(self, sub_axis: str) -> float:
        return self.weights.get(sub_axis, 1.0)

    @property
    def sub_axes(self) -> list[str]:
        return list(self.options[0].position)

    def option(self, key: str) -> LawOption:
        for o in self.options:
            if o.key == key:
                return o
        raise KeyError(f"{self.name} has no option {key!r}")


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def opt(name: str, modern: bool = False, inferable: bool = True, description: str = "",
        min_civil: float | None = None, default_stance: float = -2.0,
        requires: dict[str, float] | None = None, **position: float) -> LawOption:
    return LawOption(_slug(name), name, position, modern, inferable, default_stance,
                     description, min_civil, requires or {})


def group(name: str, category: str, *options: LawOption, modern: bool = False, key: str | None = None) -> LawGroup:
    """`key` keeps an older key when a topic is renamed (saved profiles and data use it)."""
    return LawGroup(key or _slug(name), name, category, options, modern)


# Provisional categories used while writing the catalogue; the categories
# shown to users are the thematic ones in CATEGORY_OF below.
POWER = "Power Structure"
ECONOMY = "Economy"
RIGHTS = "Human Rights"


LAW_GROUPS: list[LawGroup] = [
    # ------------------------------------------------------------------ #
    # Power structure
    # ------------------------------------------------------------------ #
    group("Governance Principles", POWER,
          opt("Monarchy", description="Hereditary head of state (a parliamentary monarchy today, an absolute one historically)", democracy=-0.2, religion=0.55, ownership=0.3),
          opt("Presidential Republic", description="Directly elected president leads the government", democracy=0.1, religion=0.0, ownership=0.1),
          opt("Parliamentary Republic", description="Government answers to parliament; the president's role is limited", democracy=-0.4, religion=-0.2, ownership=0.0),
          opt("Theocracy", min_civil=0.3, requires={"religion": 0.8}, democracy=0.8, religion=1.0, ownership=0.0),
          opt("Council Republic", inferable=False, default_stance=-0.5, description="Rule through elected workers' councils (soviets)", democracy=-0.8, religion=-0.6, ownership=-1.0),
          opt("Corporate State", min_civil=0.85, description="Parliament replaced by chambers representing economic sectors", democracy=0.6, religion=0.2, ownership=0.4),
          opt("Chiefdom", description="Power held by traditional chiefs of clans or tribes", inferable=False, democracy=0.9, religion=0.8, ownership=0.0)),
    group("Distribution of Power", POWER,
          opt("Autocracy", min_civil=0.85, democracy=1.0, ownership=0.3),
          opt("Single-Party State", min_civil=0.85, democracy=0.9, ownership=-0.7),
          opt("Oligarchy", description="A small elite of wealthy families holds power", inferable=False, democracy=0.7, ownership=0.4),
          opt("Elder Council", description="Decisions made by a council of community elders", inferable=False, democracy=0.6, ownership=-0.1),
          opt("Technocracy", inferable=False, default_stance=-0.5, description="Unelected experts run policy", democracy=0.7, ownership=0.1),
          opt("Landed Voting", description="Only landowners may vote", inferable=False, democracy=0.5, ownership=0.7),
          opt("Wealth Voting", description="Votes are weighted by wealth or taxes paid", inferable=False, democracy=0.4, ownership=0.9),
          opt("Census Suffrage", description="Only those above an income or literacy bar may vote", inferable=False, democracy=0.3, ownership=0.4),
          opt("Universal Suffrage", democracy=0.0, ownership=0.0),
          opt("Direct Democracy", modern=True, democracy=-0.9, ownership=0.0,
              description="Major laws decided by citizens in binding referendums (e.g. Switzerland)")),
    # Who can become a citizen: from exclusion by origin, through descent and
    # naturalisation rules, to birthright (merged from Citizenship and Nationality Law).
    group("Citizenship", POWER,
          opt("Ethnostate", inferable=False, nationhood=1.0, migration=1.0),
          opt("National Supremacy", min_civil=0.85, description="Only the main nationality has full citizenship; minorities tolerated", nationhood=0.9, migration=0.8),
          opt("Racial Segregation", inferable=False, nationhood=0.8, migration=0.0),
          opt("Cultural Exclusion", description="Citizenship only for accepted cultures; others excluded", nationhood=0.7, migration=0.6),
          opt("Descent Only", nationhood=0.9, migration=0.6,
              description="Citizenship only through a citizen parent"),
          opt("Restrictive Naturalisation", nationhood=0.4, migration=0.4,
              description="Long residence, language and culture tests; no birthright citizenship"),
          opt("Conditional Birthright", nationhood=0.0, migration=0.0,
              description="Children born here are citizens if a parent has lived here legally for some years"),
          opt("Unconditional Birthright", nationhood=-0.6, migration=-0.4,
              description="Anyone born here is a citizen; quick naturalisation for residents")),
    group("Church and State", POWER,
          opt("State Religion", requires={"religion": 0.8}, description="One official religion, privileged in law and public life", religion=1.0, speech=0.6),
          opt("Freedom of Conscience", description="Official religion keeps privileges, but all faiths are free", religion=0.4, speech=-0.2),
          opt("Total Separation", description="No official religion; state and churches fully separate", religion=-0.6, speech=-0.5),
          opt("State Atheism", min_civil=0.4, religion=-1.0, speech=0.7)),
    group("Bureaucracy", POWER,
          opt("Hereditary Bureaucrats", inferable=False, democracy=1.0),
          opt("Appointed Bureaucrats", democracy=0.1),
          opt("Elected Bureaucrats", democracy=-0.6)),
    group("Army Model", POWER,
          opt("Peasant Levies", description="Landlords raise troops from their peasants when needed", inferable=False, defence=0.2, democracy=0.8),
          opt("Professional Army", defence=0.2, democracy=-0.1),
          opt("National Militia", description="Citizens train part-time and defend the country when called", defence=-0.5, democracy=-0.6),
          opt("Mass Conscription", defence=0.8, democracy=0.5)),
    # National investigation police (FBI-style). Everyday police are Policing, spy
    # agencies are Intelligence Services.
    group("Internal Security", POWER,
          opt("No Home Affairs", inferable=False, default_stance=-1.0, description="No national internal-security service at all", law_order=-1.0, speech=0.0),
          opt("Minimal National Police", description="Only local police, plus a small national office for crimes that cross regions", law_order=-0.6, speech=-0.5),
          opt("National Investigation Agency", description="A national police for serious and organised crime and terrorism (like the FBI or Portugal's PJ), under judicial control", law_order=-0.15, speech=-0.2),
          opt("Expanded Security Powers", description="Broad detention, search and emergency powers for counter-terrorism, with limited court control", law_order=0.5, speech=0.4),
          opt("Secret Police", min_civil=0.85, description="Political police surveil and persecute opponents", law_order=0.9, speech=0.9)),
    group("Intelligence Services", POWER,
          opt("No Intelligence Services", description="No spy agencies at home or abroad", law_order=-1.0, speech=-0.6),
          opt("Foreign Intelligence Only", description="Agencies may only gather intelligence abroad; no domestic spying", law_order=-0.6, speech=-0.5),
          opt("Overseen Intelligence", description="Domestic and foreign intelligence, with judges' warrants and a parliamentary oversight committee", law_order=-0.1, speech=-0.2),
          opt("Broad Intelligence Powers", description="Wide powers to monitor suspects at home, with weak or secret oversight", law_order=0.5, speech=0.4),
          opt("Political Intelligence", min_civil=0.85, description="Agencies spy on opponents, journalists and activists", law_order=0.9, speech=0.9),
          modern=True),
    group("Supranational Integration", POWER,
          opt("Full Independence", sovereignty=1.0),
          opt("Trade Agreements Only", sovereignty=0.4),
          opt("Union Membership", description="Full member of a union like the EU, sovereignty pooled in some areas", sovereignty=-0.5),
          opt("Federal Union", description="A federal state with a common government, army and budget", sovereignty=-1.0),
          modern=True),

    # ------------------------------------------------------------------ #
    # Economy
    # ------------------------------------------------------------------ #
    group("Economic System", ECONOMY,
          opt("Traditionalism", description="Economy run by custom and landed elites, little state role", inferable=False, ownership=0.4, regulation=0.4),
          opt("Agrarianism", description="Economy organised around protecting farming", inferable=False, ownership=0.4, regulation=-0.8),
          opt("Interventionism", description="Market economy with heavy state investment and steering", ownership=0.1, regulation=-0.3),
          opt("Social Market Economy", modern=True, ownership=0.4, regulation=0.1,
              description="Free markets with a strong welfare state and social partners (e.g. Germany)"),
          opt("Mixed Economy", modern=True, ownership=-0.4, regulation=-0.6,
              description="Public ownership of key sectors and utilities alongside a regulated private sector"),
          opt("Laissez-Faire", ownership=0.9, regulation=1.0),
          opt("Command Economy", min_civil=0.3, description="The state plans production and owns most firms", ownership=-1.0, regulation=-1.0),
          opt("Cooperative Ownership", description="Firms owned and run by their workers", ownership=-0.9, regulation=-0.4)),
    group("Trade Policy", ECONOMY,
          opt("Isolationism", trade=1.0, sovereignty=1.0),
          opt("Mercantilism", description="Trade managed to maximise exports and state wealth", trade=0.6, sovereignty=0.6),
          opt("Protectionism", trade=0.3, sovereignty=0.3),
          opt("Free Trade", trade=-0.9, sovereignty=-0.4)),
    group("Taxation", ECONOMY,
          opt("Per-Capita Taxation", description="Everyone pays the same flat amount", welfare=0.9, fiscal=0.7),
          opt("Consumption-Based Taxation", description="Mostly taxes on goods and sales (VAT)", welfare=0.7, fiscal=0.5),
          opt("Land-Based Taxation", inferable=False, default_stance=-0.5, description="Mostly taxes on land ownership", welfare=0.3, fiscal=0.4),
          opt("Proportional Taxation", description="Flat income tax rate for everyone", welfare=0.5, fiscal=0.5),
          opt("Graduated Taxation", description="Higher incomes pay higher rates (progressive tax)", welfare=-0.3, fiscal=-0.2)),
    group("Land Reform", ECONOMY,
          opt("Serfdom", description="Peasants are bound to the land and owe labour to landlords", inferable=False, ownership=0.6, democracy=1.0),
          opt("Tenant Farmers", description="Farmers rent land from large landowners", ownership=0.8, democracy=0.5),
          opt("Commercialized Agriculture", description="Land is freely traded and farmed as a business", ownership=0.3, democracy=0.0),
          opt("Homesteading", description="Land given to families who farm it themselves", ownership=-0.3, democracy=-0.4),
          opt("Collectivized Agriculture", min_civil=0.3, description="Farms merged into state or collective farms", ownership=-1.0, democracy=0.2)),
    group("Colonization", ECONOMY,
          opt("No Colonial Affairs", nationhood=-0.4, defence=-0.3),
          opt("Colonial Resettlement", description="Settlers are sent to colonise new land", inferable=False, nationhood=0.6, defence=0.5),
          opt("Colonial Exploitation", description="Colonies are run to extract resources for the homeland", inferable=False, nationhood=0.9, defence=0.8)),
    # Everyday police forces; national security agencies are the Internal Security topic.
    group("Policing", ECONOMY,
          opt("No Police", inferable=False, default_stance=-1.0, description="Police abolished; communities keep order themselves", law_order=-1.0),
          opt("Community Policing", description="Lightly armed local officers focused on prevention, with civilian responders for mental-health calls", law_order=-0.6),
          opt("Local Police", description="Professional police (municipal or national) under civilian control, with independent complaints bodies", law_order=-0.15),
          opt("Tough Policing", description="More officers, stop-and-search powers and zero tolerance for petty crime", law_order=0.45),
          opt("Militarized Police", min_civil=0.3, description="Police with military equipment, ranks and tactics, or a national guard keeping public order", law_order=0.9)),
    group("Education System", ECONOMY,
          opt("No Schools", inferable=False, welfare=1.0, religion=0.0, ownership=0.5),
          opt("Religious Schools", welfare=0.3, religion=1.0, ownership=0.2),
          opt("School Vouchers", modern=True, welfare=0.3, religion=0.1, ownership=0.5,
              description="Public funding follows the pupil to a public or private school of the family's choice"),
          opt("Private Schools", description="Schooling mostly private and fee-paying", welfare=0.8, religion=0.0, ownership=1.0),
          opt("Public Schools", description="Free public schools for everyone", welfare=-0.3, religion=-0.2, ownership=-0.3)),
    group("Health System", ECONOMY,
          opt("No Health System", inferable=False, welfare=1.0, ownership=0.6),
          opt("Charitable Health System", welfare=0.6, ownership=0.2,
              description="Care mostly provided by charities and religious institutions"),
          opt("Private Health Insurance", welfare=0.5, ownership=0.8,
              description="Insurance bought privately or through employers; subsidies for the poor"),
          opt("Mixed Public-Private System", modern=True, welfare=0.1, ownership=0.3,
              description="Universal public coverage, with private providers contracted alongside public ones"),
          opt("Public Health Insurance", welfare=-0.4, ownership=-0.4,
              description="Universal insurance funded by contributions, paying public and private providers (e.g. Germany, France)"),
          opt("National Health Service", welfare=-0.75, ownership=-0.85,
              description="A state-run service with public hospitals and staff, paid by taxes and free when used (e.g. Portugal's SNS, Spain, Italy, the UK's NHS)")),
    # Topics added so every slider has its own topic (fiscal and innovation had none).
    group("Budget Rules", ECONOMY,
          opt("Mandatory Surpluses", description="The state must run surpluses to pay down its debt", fiscal=1.0, welfare=0.7),
          opt("Balanced Budget Rule", description="The structural deficit is capped near zero (e.g. Germany's debt brake)", fiscal=0.65, welfare=0.4),
          opt("Deficit Limit", description="Caps on the deficit and debt, such as the EU's 3% and 60% of GDP", fiscal=0.2, welfare=0.1),
          opt("Flexible Deficits", description="No binding rule; the state borrows freely, especially in downturns", fiscal=-0.45, welfare=-0.3),
          opt("Functional Finance", description="Spend whatever full employment needs, financed by the central bank if necessary (modern monetary theory)", fiscal=-0.9, welfare=-0.6),
          modern=True),
    group("Minimum Wage", ECONOMY,
          opt("No Minimum Wage", description="Wages are set freely between employers and workers", regulation=0.9, welfare=0.7),
          opt("Low Statutory Minimum", description="A legal minimum well below half the median wage (e.g. the US federal minimum)", regulation=0.4, welfare=0.4),
          opt("Sectoral Bargaining", description="No legal minimum; unions and employers agree minimum pay per sector (e.g. Italy, the Nordic countries)", regulation=0.1, welfare=0.05),
          opt("Statutory Minimum Wage", description="A legal minimum around half the median wage, updated regularly", regulation=-0.3, welfare=-0.2),
          opt("High Minimum Wage", description="A legal minimum of 60% of the median wage or more (a 'living wage')", regulation=-0.75, welfare=-0.6),
          modern=True),
    group("Pension System", ECONOMY,
          opt("Private Savings Only", description="No state pension; people save for old age on their own", welfare=0.9, fiscal=0.7, ownership=0.8),
          opt("Individual Accounts", description="Mandatory saving in private personal accounts (e.g. Chile's AFPs)", welfare=0.6, fiscal=0.5, ownership=0.7),
          opt("Mixed System", description="A basic public pension plus mandatory private accounts", welfare=0.1, fiscal=0.2, ownership=0.2),
          opt("Public Pay-As-You-Go", description="Today's workers' contributions pay today's pensions (most of Europe)", welfare=-0.45, fiscal=-0.3, ownership=-0.5),
          opt("Universal Generous Pension", description="Generous public pensions for all, with a decent minimum even for those who never contributed", welfare=-0.85, fiscal=-0.7, ownership=-0.6),
          modern=True),
    group("Innovation Policy", ECONOMY,
          opt("Strict Precaution", description="New products and technologies are banned until proven safe", innovation=-0.9),
          opt("Precautionary Principle", description="Regulators can act on uncertain risks before harm is proven (as in EU law)", innovation=-0.4),
          opt("Risk-Based Oversight", description="Rules are applied once real risks are shown", innovation=0.2),
          opt("Regulatory Sandboxes", description="Firms may test new products under lighter, temporary rules", innovation=0.6),
          opt("Permissionless Innovation", description="Anything is allowed until it causes harm", innovation=0.95),
          modern=True),
    group("Asylum Policy", RIGHTS,
          opt("No Asylum", description="Refugees are not accepted", migration=1.0, nationhood=0.8),
          opt("Offshore Processing", description="Asylum seekers are sent to other countries while their claims are examined (e.g. Australia's Nauru)", migration=0.7, nationhood=0.5),
          opt("Fast-Track Border Procedures", description="Quick decisions at the border, with detention while waiting (e.g. the EU's Migration Pact, in force since June 2026)", migration=0.35, nationhood=0.25),
          opt("Standard Asylum Rights", description="Protection under the Refugee Convention, examined case by case inside the country", migration=-0.2, nationhood=-0.1),
          opt("Generous Protection", description="Humanitarian visas and broad protection, including for people fleeing disasters", migration=-0.75, nationhood=-0.4),
          modern=True),
    group("Climate Policy", ECONOMY,
          opt("No Climate Policy", climate=1.0, regulation=0.8),
          opt("Voluntary Targets", climate=0.4, regulation=0.4),
          opt("Carbon Pricing", climate=-0.3, regulation=0.0),
          opt("Decarbonization Mandates", climate=-0.9, regulation=-0.7),
          modern=True),
    group("Nature Protection", ECONOMY,
          opt("Unrestricted Development", conservation=1.0),
          opt("Environmental Review", conservation=0.2),
          opt("Protected Areas", conservation=-0.4),
          opt("Rewilding", conservation=-0.9),
          modern=True),
    # Rules for artificial intelligence specifically; how new products in general are
    # approved is Innovation Policy.
    group("AI Regulation", ECONOMY,
          opt("Unregulated Tech", ai=1.0, regulation=0.9,
              description="No AI-specific rules; general law only"),
          opt("Industry Self-Regulation", ai=0.5, regulation=0.5,
              description="Companies follow voluntary codes and standards"),
          opt("Risk-Based Regulation", ai=0.0, regulation=-0.2,
              description="Rules scale with risk; high-risk AI uses need approval (e.g. the EU AI Act)"),
          opt("Strict Licensing", ai=-0.6, regulation=-0.7,
              description="Advanced AI models need a government licence before release"),
          opt("Development Moratorium", ai=-1.0, regulation=-0.8,
              description="A pause on developing the most advanced AI systems"),
          modern=True, key="technology_regulation"),
    group("Genetic Engineering", ECONOMY,
          opt("Banned", biotech=-1.0, morality=0.6,
              description="No genetically modified crops or human genetic editing"),
          opt("Strictly Limited", biotech=-0.4, morality=0.2,
              description="GM crops tightly restricted; human gene editing only for research (EU-style)"),
          opt("Case-by-Case Approval", biotech=0.3, morality=0.0,
              description="Approved product by product, including gene therapies and new crops"),
          opt("Open Research and Enhancement", biotech=1.0, morality=-0.4,
              description="Few limits, including human genetic enhancement"),
          modern=True),
    group("Public Surveillance", ECONOMY,
          opt("No Public Cameras", law_order=-1.0, speech=-0.4,
              description="No state cameras in public spaces"),
          opt("Limited CCTV", law_order=-0.2, speech=0.0,
              description="Cameras only at specific risk sites, with strict data rules"),
          opt("Widespread CCTV", law_order=0.4, speech=0.2,
              description="Cameras across city centres and transport"),
          opt("Live Facial Recognition", min_civil=0.5, law_order=1.0, speech=0.6,
              description="Cameras identify people in real time"),
          modern=True),
    group("Criminal Justice", ECONOMY,
          opt("Restorative Justice", law_order=-1.0, morality=-0.3,
              description="Repairing harm through mediation and community work; prison as a last resort"),
          opt("Rehabilitative System", law_order=-0.4, morality=-0.1,
              description="Short sentences focused on education, treatment and reintegration"),
          opt("Proportional Sentencing", law_order=0.2, morality=0.1,
              description="Punishment matched to the crime, with parole and rehabilitation"),
          opt("Punitive System", law_order=0.6, morality=0.4,
              description="Long sentences and strict parole as deterrence"),
          opt("Zero Tolerance", min_civil=0.6, law_order=1.0, morality=0.6,
              description="Mandatory minimums and maximum sentences, even for minor crimes"),
          modern=True),
    group("Government Transparency", POWER,
          opt("State Secrecy", min_civil=0.6, democracy=0.9, speech=0.8,
              description="Government records are secret and leaks are prosecuted"),
          opt("Limited Disclosure", democracy=0.4, speech=0.3,
              description="Some records can be requested, with broad exemptions"),
          opt("Freedom of Information", democracy=-0.1, speech=-0.1,
              description="A legal right to public documents, with an independent appeals body"),
          opt("Radical Transparency", democracy=-0.8, speech=-0.5,
              description="All non-personal government data, contracts and meetings published by default, with a lobbying register"),
          modern=True),
    group("Territorial Organization", POWER,
          opt("Confederation", inferable=False, default_stance=-0.5, territory=-1.0, democracy=-0.4,
              description="Regions are nearly sovereign; the centre only does what they delegate"),
          opt("Federal State", territory=-0.7, democracy=-0.3,
              description="Regions with their own constitutions, parliaments and wide powers (e.g. Germany)"),
          opt("Regionalised State", territory=-0.3, democracy=-0.2,
              description="Elected regional governments with significant powers (e.g. Spain, Italy)"),
          opt("Unitary with Autonomous Regions", territory=0.2, democracy=0.0,
              description="Central state, with self-government only for some regions (e.g. Portugal's Azores and Madeira)"),
          opt("Centralised Unitary State", territory=0.8, democracy=0.4,
              description="Almost all power in the national government"),
          modern=True),
    group("Foreign Policy", POWER,
          opt("Hawk", defence=1.0, sovereignty=0.4,
              description="Strong military posture; deter and confront rivals"),
          opt("Realpolitik", defence=0.4, sovereignty=0.6,
              description="Pursue the national interest; deal with anyone"),
          opt("Isolationism", defence=-0.2, sovereignty=1.0,
              description="Stay out of foreign conflicts and avoid binding alliances"),
          opt("Humanitarian Interventionism", defence=0.5, sovereignty=-0.8,
              description="Use force to stop atrocities and defend democracy abroad"),
          opt("Multilateralism", defence=0.0, sovereignty=-0.5,
              description="Act through the UN, EU and NATO; force only with an international mandate"),
          opt("Pacifist Diplomacy", defence=-1.0, sovereignty=-0.4,
              description="Diplomacy, aid and disarmament; no military action abroad"),
          modern=True),
    group("Defence Spending", POWER,
          opt("War Economy", defence=1.0, description="6% of GDP or more, as in countries at or near war"),
          opt("High Spending", defence=0.65, description="3.5-5% of GDP (NATO's 2035 target is 5%, of which 3.5% core defence)"),
          opt("Substantial Spending", defence=0.3, description="2-3.5% of GDP (the world average is about 2.5%)"),
          opt("Moderate Spending", defence=-0.15, description="1-2% of GDP"),
          opt("Minimal Spending", defence=-0.6, description="Under 1% of GDP: a small force for territorial defence and disasters"),
          opt("No Armed Forces", inferable=False, default_stance=-1.0, defence=-1.0,
              description="No military at all (e.g. Costa Rica); only police and civil protection"),
          modern=True),
    group("Animal Welfare", ECONOMY,
          opt("Minimal Animal Protection", conservation=0.8, regulation=0.7,
              description="Animals are property; only gross cruelty is punished"),
          opt("Animal Welfare Standards", conservation=0.0, regulation=0.0,
              description="Cruelty is a crime and farms follow welfare rules; traditions like bullfighting stay legal"),
          opt("Strong Animal Rights", conservation=-0.8, regulation=-0.6,
              description="Bullfighting, circus animals and fur farming banned; strict farm-welfare rules"),
          modern=True),
    group("Housing Policy", ECONOMY,
          opt("Free Housing Market", ownership=0.9, regulation=0.9, conservation=0.6),
          opt("Zoning Liberalization", ownership=0.4, regulation=0.6, conservation=0.4),
          opt("Restrictive Zoning", ownership=0.4, regulation=-0.4, conservation=-0.5),
          opt("Rent Control", ownership=-0.3, regulation=-0.7, conservation=0.0),
          opt("Social Housing Program", ownership=-0.7, regulation=-0.4, conservation=0.0),
          modern=True),
    group("Energy Mix", ECONOMY,
          opt("Fossil-Led", climate=1.0, conservation=0.8),
          opt("Balanced Mix", climate=0.3, conservation=0.3),
          opt("Nuclear and Renewables", climate=-0.5, conservation=0.2),
          opt("Renewables Only", climate=-0.8, conservation=-0.7),
          modern=True),

    # ------------------------------------------------------------------ #
    # Human rights
    # ------------------------------------------------------------------ #
    group("Free Speech", RIGHTS,
          opt("Outlawed Dissent", min_civil=0.7, speech=1.0,
              description="Criticising the government is a crime"),
          opt("Censorship", min_civil=0.5, speech=0.6,
              description="Some opposition tolerated, but the state vets what is published"),
          opt("Right of Assembly", speech=0.4,
              description="No prior censorship; people may organise and protest, but some parties or political speech can be banned"),
          opt("Protected Speech", speech=-0.3,
              description="Includes the right of assembly, and political speech is constitutionally protected (hate speech is a separate topic)")),
    group("Hate Speech Laws", RIGHTS,
          opt("No Hate Speech Laws", speech=-0.9, nationhood=0.3, religion=0.0,
              description="Only direct threats and incitement to violence are crimes"),
          opt("Incitement to Hatred Banned", speech=-0.2, nationhood=-0.2, religion=-0.2,
              description="Inciting hatred or violence against a group is a crime (most of Europe)"),
          opt("Broad Hate Speech Laws", speech=0.5, nationhood=-0.6, religion=-0.4,
              description="Insulting or degrading speech about protected groups is a crime, online too"),
          opt("Blasphemy and Insult Laws", min_civil=0.4, requires={"religion": 0.75}, speech=0.8, nationhood=0.3, religion=0.9,
              description="Insulting religion, the nation or its symbols is also a crime"),
          modern=True),
    group("Press and Media", RIGHTS,
          opt("State-Controlled Media", min_civil=0.4, speech=1.0, ownership=-0.6,
              description="Main outlets are state-run; independent media are restricted"),
          opt("Licensed Press", min_civil=0.5, speech=0.5, ownership=0.0,
              description="Outlets need a government licence that can be revoked"),
          opt("Independent Regulator", speech=-0.2, ownership=-0.2,
              description="An independent body sets standards; public broadcaster alongside private media"),
          opt("Unregulated Press", speech=-0.9, ownership=0.8,
              description="No media regulator; only general laws such as libel apply"),
          modern=True),
    group("Labor Rights", RIGHTS,
          opt("No Workers' Rights", inferable=False, default_stance=-1.5, regulation=1.0, welfare=1.0),
          opt("Regulatory Bodies", description="Inspectors enforce basic safety rules; few worker rights", regulation=0.3, welfare=0.3),
          opt("Worker Protections", description="Includes regulatory bodies, plus legal rights to unionise and strike, and protection from unfair dismissal", regulation=-0.6, welfare=-0.5)),
    # Added for real bills such as Spain's 2025 proposal to cut the week to 37.5 hours.
    group("Working Hours", RIGHTS,
          opt("No Legal Limit", description="No maximum working week; hours are agreed in each contract", regulation=0.9, welfare=0.7),
          opt("48-Hour Week", description="Maximum 48 hours a week (the EU minimum standard, e.g. Germany, Peru)", regulation=0.4, welfare=0.3),
          opt("40-Hour Week", description="Standard 40-hour week, with overtime paid above it", regulation=-0.1, welfare=0.0),
          opt("37.5-Hour Week", description="Standard week cut to 37.5 hours without loss of pay", regulation=-0.4, welfare=-0.3),
          opt("35-Hour Week", description="Standard 35-hour week (e.g. France)", regulation=-0.65, welfare=-0.55),
          opt("Four-Day Week", description="32 hours over four days, without loss of pay", regulation=-0.9, welfare=-0.8),
          modern=True),
    group("Children's Rights", RIGHTS,
          opt("Child Labor Allowed", inferable=False, welfare=1.0, morality=0.8),
          opt("Restricted Child Labor", inferable=False, description="Children may work, but not in the most dangerous jobs", welfare=0.9, morality=0.7),
          opt("Compulsory Primary School", inferable=False, description="Includes the child-labour restrictions; all children must attend primary school", welfare=0.5, morality=0.5),
          opt("Compulsory Secondary Education", description="School is compulsory until 16-18 and child labour is banned", welfare=0.0, morality=0.2),
          opt("Child Protection Laws", description="Includes compulsory schooling, plus a legal ban on physical punishment (also at home) and a children's ombudsman", welfare=-0.5, morality=-0.4),
          opt("Children's Participation", description="Includes protection, plus voting at 16 and children's views heard in decisions about them", welfare=-0.85, morality=-0.85),
          modern=True),
    group("Rights of Women", RIGHTS,
          opt("Legal Guardianship", description="Women are under the legal authority of a male guardian", inferable=False, gender=1.0),
          opt("Propertied Women", description="Women may own and inherit property", inferable=False, gender=0.85),
          opt("Women in the Workplace", description="Includes property rights; women may work in any profession, but not vote", inferable=False, gender=0.7),
          opt("Women's Suffrage", description="Includes the rights below, plus the right to vote and stand for office", gender=0.0),
          opt("Gender Equality Laws", description="Includes suffrage, plus anti-discrimination, equal pay and parity laws", modern=True, gender=-0.7)),
    group("Welfare", RIGHTS,
          opt("No Social Security", inferable=False, default_stance=-1.5, welfare=1.0),
          opt("Poor Laws", inferable=False, default_stance=-1.5, description="Minimal relief for the destitute, often in workhouses", welfare=0.8),
          opt("Wage Subsidies", inferable=False, default_stance=-1.0, description="Minimal state: only in-work benefits for low earners", welfare=0.7),
          # Pensions are the Pension System topic; Welfare covers the other social benefits.
          opt("Social Insurance", description="Includes wage subsidies, plus contribution-based unemployment, sickness and disability benefits", welfare=-0.1),
          opt("Expanded Welfare State", modern=True, welfare=-0.6,
              description="Includes social insurance, plus a guaranteed minimum income and generous unemployment and child benefits"),
          opt("Universal Basic Income", modern=True, welfare=-1.0,
              description="Every citizen receives a regular unconditional payment")),
    group("Migration", RIGHTS,
          opt("No Migration Controls", migration=-1.0, description="Anyone may move here and stay"),
          opt("Liberal Migration", modern=True, migration=-0.5,
              description="Easy work visas, family reunification and regularisation of undocumented migrants"),
          opt("Migration Controls", description="Immigration allowed within quotas and visa rules", migration=0.0),
          opt("Restrictive Quotas", modern=True, migration=0.5,
              description="Low quotas, skills-based selection, stricter asylum and faster deportation"),
          opt("Closed Borders", migration=1.0, description="Immigration stopped except in rare cases")),
    group("Slavery", RIGHTS,
          opt("Slavery Banned", nationhood=0.0, democracy=0.0, ownership=0.0),
          opt("Debt Slavery", description="People can be forced to work off debts", inferable=False, nationhood=0.85, democracy=0.85, ownership=0.85),
          opt("Legacy Slavery", description="Existing slaves stay enslaved, but the slave trade is banned", inferable=False, nationhood=0.95, democracy=0.95, ownership=0.95),
          opt("Slave Trade", inferable=False, nationhood=1.0, democracy=1.0, ownership=1.0)),
    group("LGBT Rights", RIGHTS,
          opt("Criminalized", min_civil=0.75, gender=1.0, religion=1.0,
              description="Same-sex relationships are a crime"),
          opt("No Recognition", gender=0.6, religion=0.5),
          opt("Civil Unions", gender=0.1, religion=0.1),
          opt("Marriage Equality", description="Same-sex couples can marry, but not adopt jointly", gender=-0.5, religion=-0.25),
          opt("Marriage and Adoption", description="Same-sex couples can marry and adopt children on equal terms", gender=-0.8, religion=-0.45),
          modern=True),
    group("Gender Recognition", RIGHTS,
          opt("Not Recognised", description="Legal sex can't be changed", gender=0.7, religion=0.5),
          opt("Medical Requirements", description="Legal sex can be changed after a diagnosis, treatment or court approval", gender=0.1, religion=0.1),
          opt("Self-Identification", description="Legal sex changed by a simple declaration at the registry", gender=-0.7, religion=-0.3),
          modern=True),
    group("Abortion", RIGHTS,
          opt("Total Ban", requires={"religion": 0.8}, description="Abortion illegal in all cases", morality=1.0, religion=0.9),
          opt("Medical Exceptions Only", morality=0.5, religion=0.4),
          opt("Legal Early Term", morality=-0.2, religion=-0.2),
          opt("Legal on Request", morality=-0.8, religion=-0.6),
          modern=True),
    group("Drug Policy", RIGHTS,
          opt("Harsh Prohibition", morality=0.9, law_order=0.9),
          opt("Prohibition", morality=0.4, law_order=0.3),
          opt("Decriminalization", morality=-0.3, law_order=-0.4),
          opt("Regulated Legal Market", morality=-0.8, law_order=-0.5),
          modern=True),
    group("Minority Rights", RIGHTS,
          opt("No Protections", nationhood=0.9, migration=0.5,
              description="Private discrimination against minorities is legal"),
          opt("Formal Equality", nationhood=0.4, migration=0.2,
              description="Equal before the law, but no specific anti-discrimination rules"),
          opt("Anti-Discrimination Laws", nationhood=-0.1, migration=0.0,
              description="Discrimination in jobs, housing and services is banned, with a body to enforce it"),
          opt("Affirmative Action", nationhood=-0.6, migration=-0.3,
              description="Quotas and targeted programmes for disadvantaged minorities"),
          opt("Guaranteed Representation", nationhood=-0.9, migration=-0.4,
              description="Reserved seats and official language rights for minorities"),
          modern=True),
    group("Historical Reparations", RIGHTS,
          opt("Celebrate the Colonial Past", nationhood=0.9,
              description="Official history presents colonialism as a national achievement"),
          opt("No Official Acknowledgement", nationhood=0.4,
              description="The state takes no position on colonialism and the slave trade"),
          opt("Official Apology", nationhood=-0.2,
              description="A formal state apology for colonialism and the slave trade"),
          opt("Memorial and Education", nationhood=-0.5,
              description="Apology plus memorials, school curricula and opened archives"),
          opt("Financial Reparations", nationhood=-0.9,
              description="Compensation to descendants and affected countries"),
          modern=True),
    group("Assisted Dying", RIGHTS,
          opt("Banned", morality=0.8, religion=0.7, description="Euthanasia and assisted suicide are crimes"),
          opt("Refusing Treatment Only", morality=0.3, religion=0.3,
              description="Patients may refuse life-sustaining treatment, nothing more"),
          opt("Terminal Illness Only", morality=-0.3, religion=-0.2,
              description="Assisted dying for terminally ill adults with a short prognosis"),
          opt("Unbearable Suffering", morality=-0.7, religion=-0.5,
              description="Also for serious incurable illness or injury with unbearable suffering"),
          modern=True),
    group("Sex Work", RIGHTS,
          opt("Fully Criminalised", morality=0.8, law_order=0.6,
              description="Selling and buying sex are crimes"),
          opt("Nordic Model", morality=0.3, law_order=0.2,
              description="Buying sex is a crime, selling is not"),
          opt("Decriminalised", morality=-0.4, law_order=-0.4,
              description="Not a crime, but no specific regulation; pimping stays illegal"),
          opt("Regulated Profession", morality=-0.8, law_order=-0.2,
              description="Licensed, taxed and covered by labour law"),
          modern=True),
    group("Capital Punishment", RIGHTS,
          opt("Widely Used", min_civil=0.85, law_order=1.0, morality=0.8),
          opt("Gravest Crimes Only", min_civil=0.5, description="Death penalty kept for murder and terrorism", law_order=0.7, morality=0.5),
          opt("Abolished", law_order=0.0, morality=0.0),
          modern=True),
    group("Digital Privacy", RIGHTS,
          opt("Mass Surveillance", min_civil=0.4, law_order=1.0, speech=0.6),
          opt("Warranted Surveillance", law_order=0.2, speech=0.0),
          opt("Strong Privacy Protections", law_order=-0.7, speech=-0.6),
          modern=True),
]

# Secondary-axis weights per group (main axis stays 1), see LawGroup.weights.
GROUP_WEIGHTS: dict[str, dict[str, float]] = {
    "budget_rules": {'welfare': 0.4},
    "minimum_wage": {'welfare': 0.5},
    "pension_system": {'fiscal': 0.4, 'ownership': 0.4},
    "asylum_policy": {'nationhood': 0.4},
    "governance_principles": {'religion': 0.6, 'ownership': 0.4},
    "distribution_of_power": {'ownership': 0.3},
    "citizenship": {'migration': 0.6},
    "church_and_state": {'speech': 0.4},
    "army_model": {'democracy': 0.4},
    "internal_security": {'speech': 0.6},
    "intelligence_services": {'speech': 0.6},
    "children_s_rights": {'morality': 0.5},
    "trade_policy": {'sovereignty': 0.5},
    "land_reform": {'democracy': 0.4},
    "animal_welfare": {'regulation': 0.4},
    "technology_regulation": {'regulation': 0.5},
    "genetic_engineering": {'morality': 0.4},
    "public_surveillance": {'speech': 0.4},
    "criminal_justice": {'morality': 0.3},
    "territorial_organization": {'democracy': 0.4},
    "foreign_policy": {'sovereignty': 0.7},
    "assisted_dying": {'religion': 0.5},
    "sex_work": {'law_order': 0.4},
    "government_transparency": {'speech': 0.6},
    "minority_rights": {'migration': 0.4},
    "education_system": {'religion': 0.5},
    "taxation": {'fiscal': 0.4},
    # Hate speech laws protect minorities: decided by citizenship views first.
    "hate_speech_laws": {'speech': 0.6, 'religion': 0.5},
    "press_and_media": {'ownership': 0.4},
    "lgbt_rights": {'religion': 0.5},
    "abortion": {'religion': 0.6},
    "drug_policy": {'law_order': 0.6},
    "capital_punishment": {'morality': 0.5},
    "digital_privacy": {'speech': 0.5},
}
# Descriptions for options defined above without one.
DESCRIPTIONS: dict[tuple[str, str], str] = {
    ("governance_principles", "theocracy"): "Religious leaders rule and religious law is state law",
    ("distribution_of_power", "autocracy"): "One ruler holds power, with no meaningful elections",
    ("distribution_of_power", "single_party_state"): "Only one party is allowed; elections offer no real choice",
    ("distribution_of_power", "universal_suffrage"): "Every adult citizen elects representatives",
    ("bureaucracy", "hereditary_bureaucrats"): "Public offices pass down through noble or family lines",
    ("bureaucracy", "appointed_bureaucrats"): "Civil servants are hired or appointed by the government",
    ("bureaucracy", "elected_bureaucrats"): "Key officials such as judges, sheriffs or prosecutors are elected",
    ("church_and_state", "state_atheism"): "The state discourages or restricts religion",
    ("citizenship", "ethnostate"): "Only members of one ethnic group can be citizens",
    ("citizenship", "racial_segregation"): "Groups are legally separated and unequal",
    ("supranational_integration", "full_independence"): "No membership of supranational unions",
    ("supranational_integration", "trade_agreements_only"): "Cooperation limited to trade deals, no shared institutions",
    ("army_model", "professional_army"): "A volunteer force of career soldiers",
    ("army_model", "mass_conscription"): "Compulsory military service for young people",
    ("colonization", "no_colonial_affairs"): "No colonies or overseas exploitation",
    ("capital_punishment", "widely_used"): "Death penalty for many serious crimes",
    ("capital_punishment", "abolished"): "No death penalty for any crime",
    ("digital_privacy", "mass_surveillance"): "The state monitors communications in bulk",
    ("digital_privacy", "warranted_surveillance"): "Communications monitored only with a judge's warrant",
    ("digital_privacy", "strong_privacy_protections"): "Strict data-protection law and limits on monitoring (e.g. GDPR)",
    ("economic_system", "laissez_faire"): "Free markets with minimal state intervention",
    ("trade_policy", "isolationism"): "Little or no foreign trade",
    ("trade_policy", "protectionism"): "Tariffs and quotas protect domestic producers",
    ("trade_policy", "free_trade"): "Low tariffs and open markets",
    ("labor_rights", "no_workers_rights"): "No legal protections for workers",
    ("housing_policy", "free_housing_market"): "Prices and building decided by the market",
    ("housing_policy", "zoning_liberalization"): "Fewer restrictions so more homes can be built",
    ("housing_policy", "restrictive_zoning"): "Strict planning limits on new building",
    ("housing_policy", "rent_control"): "Legal limits on rent levels and increases",
    ("housing_policy", "social_housing_program"): "Large-scale public housing at affordable rents",
    ("welfare", "no_social_security"): "No state benefits or pensions",
    ("health_system", "no_health_system"): "No organised healthcare; people pay doctors directly",
    ("education_system", "no_schools"): "No organised schooling",
    ("education_system", "religious_schools"): "Schooling mainly provided by religious institutions",
    ("climate_policy", "no_climate_policy"): "No climate measures",
    ("climate_policy", "voluntary_targets"): "Non-binding emission goals and incentives",
    ("climate_policy", "carbon_pricing"): "A price on emissions through taxes or permit trading",
    ("climate_policy", "decarbonization_mandates"): "Binding targets and bans on fossil technologies",
    ("energy_mix", "fossil_led"): "Mainly coal, oil and gas",
    ("energy_mix", "balanced_mix"): "A mix of fossil, nuclear and renewable sources",
    ("energy_mix", "nuclear_and_renewables"): "Low-carbon power from nuclear plus renewables",
    ("energy_mix", "renewables_only"): "Wind, solar, hydro and other renewables only; no nuclear",
    ("nature_protection", "unrestricted_development"): "No special protection for natural areas",
    ("nature_protection", "environmental_review"): "Projects need an environmental impact assessment",
    ("nature_protection", "protected_areas"): "Networks of parks and reserves (e.g. Natura 2000)",
    ("nature_protection", "rewilding"): "Large areas returned to nature (e.g. 30% of land protected)",
    ("lgbt_rights", "no_recognition"): "Same-sex relationships legal but not recognised",
    ("lgbt_rights", "civil_unions"): "Legal partnerships for same-sex couples, not marriage",
    ("lgbt_rights", "marriage_equality"): "Same-sex couples can marry and adopt",
    ("abortion", "medical_exceptions_only"): "Only when the mother's life or health is at risk",
    ("abortion", "legal_early_term"): "On request in the first weeks of pregnancy (e.g. 10-12 weeks)",
    ("abortion", "legal_on_request"): "On request until late in pregnancy",
    ("drug_policy", "harsh_prohibition"): "Drug use punished with prison",
    ("drug_policy", "prohibition"): "Drugs illegal, with fines or treatment for users",
    ("drug_policy", "decriminalization"): "Personal use is not a crime; dealing still is (e.g. Portugal since 2001)",
    ("drug_policy", "regulated_legal_market"): "Drugs sold legally under state regulation",
    ("children_s_rights", "child_labor_allowed"): "Children may work like adults",
    ("slavery", "slavery_banned"): "Slavery is illegal",
    ("slavery", "slave_trade"): "Buying and selling people is legal",
}

# Thematic categories shown to users, in display order.
CATEGORY_OF: dict[str, list[str]] = {
    "Power Structure": ["governance_principles", "distribution_of_power", "territorial_organization",
                        "government_transparency",
                        "bureaucracy", "church_and_state", "citizenship"],
    "Foreign & Defence": ["supranational_integration", "foreign_policy", "defence_spending",
                          "army_model", "colonization"],
    "Justice & Security": ["internal_security", "intelligence_services", "policing", "criminal_justice", "capital_punishment",
                           "public_surveillance", "digital_privacy"],
    "Economy": ["economic_system", "trade_policy", "taxation", "budget_rules", "labor_rights", "working_hours", "minimum_wage", "land_reform",
                "housing_policy"],
    "Public Services": ["welfare", "pension_system", "health_system", "education_system"],
    "Environment & Technology": ["climate_policy", "energy_mix", "nature_protection", "animal_welfare",
                                 "technology_regulation", "genetic_engineering", "innovation_policy"],
    "Rights & Freedoms": ["free_speech", "hate_speech_laws", "press_and_media", "rights_of_women",
                          "lgbt_rights", "gender_recognition", "abortion", "assisted_dying", "sex_work", "drug_policy",
                          "migration", "asylum_policy", "children_s_rights", "slavery", "minority_rights",
                          "historical_reparations"],
}
CATEGORIES = list(CATEGORY_OF)
_CATEGORY = {key: category for category, keys in CATEGORY_OF.items() for key in keys}
# Groups ordered by category, then by the order listed above.
_ORDER = [key for keys in CATEGORY_OF.values() for key in keys]
# Every option is inferred from the sliders except slavery, which an avatar
# never picks on its own. Historical options that take away basic rights are
# inferred only for clearly authoritarian profiles, like secret police.
ALWAYS_EXPLICIT = {("slavery", "debt_slavery"), ("slavery", "legacy_slavery"), ("slavery", "slave_trade")}
AUTHORITARIAN_ONLY = {
    ("governance_principles", "chiefdom"), ("distribution_of_power", "oligarchy"),
    ("distribution_of_power", "elder_council"), ("distribution_of_power", "landed_voting"),
    ("distribution_of_power", "wealth_voting"), ("distribution_of_power", "census_suffrage"),
    ("bureaucracy", "hereditary_bureaucrats"), ("citizenship", "ethnostate"), ("citizenship", "racial_segregation"),
    ("army_model", "peasant_levies"), ("colonization", "colonial_resettlement"),
    ("colonization", "colonial_exploitation"), ("economic_system", "traditionalism"), ("land_reform", "serfdom"),
    ("health_system", "no_health_system"), ("education_system", "no_schools"),
    ("rights_of_women", "legal_guardianship"), ("rights_of_women", "propertied_women"),
    ("rights_of_women", "women_in_the_workplace"), ("children_s_rights", "child_labor_allowed"),
    ("children_s_rights", "restricted_child_labor"),
}
AUTHORITARIAN_GATE = 0.85
# Options at one extreme of the sliders: minimum / maximum scores to be inferred.
EXTREME_REQUIRES = {
    ("welfare", "wage_subsidies"): {"welfare": 0.75},
    ("welfare", "poor_laws"): {"welfare": 0.85},
    ("welfare", "no_social_security"): {"welfare": 0.92},
    ("labor_rights", "no_workers_rights"): {"regulation": 0.85, "welfare": 0.85},
    ("taxation", "land_based_taxation"): {"fiscal": 0.85},
    ("distribution_of_power", "technocracy"): {"democracy": 0.8},
    ("children_s_rights", "compulsory_primary_school"): {"welfare": 0.6},
}
EXTREME_BELOW = {
    ("governance_principles", "council_republic"): {"ownership": -0.8, "democracy": -0.7},
    ("internal_security", "no_home_affairs"): {"law_order": -0.95},
    ("policing", "no_police"): {"law_order": -0.95},
    ("intelligence_services", "no_intelligence_services"): {"law_order": -0.9},
    ("economic_system", "agrarianism"): {"regulation": -0.5},
    ("defence_spending", "no_armed_forces"): {"defence": -0.9},
}


def _describe(g: LawGroup) -> tuple[LawOption, ...]:
    options = []
    for o in g.options:
        o = replace(o, description=o.description or DESCRIPTIONS.get((g.key, o.key), ""))
        if (g.key, o.key) not in ALWAYS_EXPLICIT:
            o = replace(o, inferable=True)
            if (g.key, o.key) in AUTHORITARIAN_ONLY:
                o = replace(o, min_civil=AUTHORITARIAN_GATE)
            o = replace(o, requires={**o.requires, **EXTREME_REQUIRES.get((g.key, o.key), {})},
                        below={**o.below, **EXTREME_BELOW.get((g.key, o.key), {})})
        options.append(o)
    return tuple(options)


LAW_GROUPS = sorted((replace(g, weights=GROUP_WEIGHTS.get(g.key, {}), category=_CATEGORY[g.key],
                             options=_describe(g))
                     for g in LAW_GROUPS), key=lambda g: _ORDER.index(g.key))

LAW_GROUP_BY_KEY = {g.key: g for g in LAW_GROUPS}


def _check_catalog() -> None:
    for g in LAW_GROUPS:
        keys = set(g.sub_axes)
        for o in g.options:
            assert set(o.position) == keys, f"{g.name}/{o.name}: inconsistent axes"
        assert any(o.inferable for o in g.options), f"{g.name}: nothing inferable"
        assert set(g.weights) <= keys, f"{g.name}: weight on an unused axis"
        for o in g.options:
            assert o.description, f"{g.name}/{o.name}: missing description"


_check_catalog()
