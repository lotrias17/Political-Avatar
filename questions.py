"""Quiz statements. Agreeing moves the user in the direction of the weights."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    text: str
    # Sub-axis key -> weight. A question may load on several sub-axes.
    weights: dict[str, float]
    # How far along its main direction someone must be to agree, in [-1, 1]:
    # 0 = a moderate statement (agreed by everyone on its side), negative = a
    # mild statement most people accept, positive = a strong statement only
    # committed supporters accept. Used by the scoring model in avatar.py.
    extremity: float = 0.0

    @property
    def main_axis(self) -> str:
        return max(self.weights, key=lambda k: abs(self.weights[k]))


QUESTIONS: list[Question] = [
    # Economic: market regulation
    Question("Large corporations need stronger regulation to protect consumers and workers.",
             {"regulation": -1.0}),
    Question("Most business regulations do more harm than good.",
             {"regulation": 1.0}),
    Question("Labor unions have too much power.",
             {"regulation": 1.0}),
    # Economic: fiscal policy
    Question("The government should keep a balanced budget, even if that means cutting public services.",
             {"fiscal": 1.0}),
    Question("Taxes on the wealthy should be raised to fund public investment.",
             {"fiscal": -1.0, "regulation": -0.3}),
    Question("Lowering taxes on businesses ultimately benefits everyone.",
             {"fiscal": 1.0}),
    # Economic: welfare state
    Question("The government should guarantee a minimum income for every citizen.",
             {"welfare": -1.0}),
    Question("Healthcare should be free at the point of use and funded by taxes.",
             {"welfare": -1.0}),
    Question("People who are able to work but don't should not receive welfare benefits.",
             {"welfare": 1.0}),
    # Economic: ownership
    Question("Key industries such as energy and water should be publicly owned.",
             {"ownership": -1.0}),
    Question("Free markets allocate resources better than governments do.",
             {"ownership": 1.0, "regulation": 0.3}),
    Question("Housing should be treated as a public good rather than a market commodity.",
             {"ownership": -1.0}),
    # Civil: law & order
    Question("The state should be allowed to monitor online communications to prevent crime.",
             {"law_order": 1.0}),
    Question("Protesters who block roads should face harsh penalties.",
             {"law_order": 1.0}),
    Question("Prisons should focus on rehabilitation rather than punishment.",
             {"law_order": -1.0}),
    # Civil: expression
    Question("The government should be able to shut down media outlets that spread disinformation.",
             {"speech": 1.0}),
    # Half weight: hate speech laws have their own law group, and supporting
    # them isn't the same as supporting state censorship.
    Question("Hate speech should be a criminal offense.",
             {"speech": 0.5}),
    Question("Even deeply offensive opinions deserve legal protection.",
             {"speech": -1.0}),
    # Civil: power
    Question("Strong leadership matters more than checks and balances.",
             {"democracy": 1.0}),
    Question("Citizens should vote directly on major laws through referendums.",
             {"democracy": -1.0}),
    Question("Important decisions are best left to experts rather than voters.",
             {"democracy": 0.7}),
    # Civil: territory
    Question("Regions should have their own elected governments with real powers.",
             {"territory": -1.0}),
    Question("Important decisions should be taken at national level, not by regions or municipalities.",
             {"territory": 1.0}),
    # Societal: gender & sexuality
    Question("Same-sex couples should have the same adoption rights as any other couple.",
             {"gender": -1.0}),
    Question("Schools should teach about gender identity.",
             {"gender": -1.0}),
    Question("A woman's primary role is to care for her family.",
             {"gender": 1.0}),
    # Societal: religion
    Question("Religion should play a role in public life and policy.",
             {"religion": 1.0}),
    Question("Religious symbols should be kept out of public institutions.",
             {"religion": -1.0}),
    # Societal: personal morality
    Question("Recreational drug use should be a personal choice, not a crime.",
             {"morality": -1.0}),
    Question("Abortion should be legal on request.",
             {"morality": -1.0}),
    Question("Euthanasia should be legal for terminally ill patients who request it.",
             {"morality": -1.0}),
    Question("Society should preserve its traditional values and customs.",
             {"morality": 1.0}),
    # Diplomatic: migration
    Question("Immigration enriches our country culturally and economically.",
             {"migration": -1.0}),
    Question("Asylum rules should be made stricter.",
             {"migration": 1.0}),
    # Diplomatic: citizenship
    Question("Newcomers should give up their own culture and fully adopt ours.",
             {"nationhood": 1.0}),
    Question("Being a true citizen of our country has nothing to do with ethnicity or ancestry.",
             {"nationhood": -1.0}),
    # Diplomatic: integration
    Question("International bodies like the UN or EU should have more say over national policy.",
             {"sovereignty": -1.0}),
    Question("Our country should leave international agreements that limit its freedom of action.",
             {"sovereignty": 1.0}),
    # Diplomatic: trade
    Question("Our country should prioritize domestic production even if goods become more expensive.",
             {"trade": 1.0}),
    Question("Free trade agreements benefit our country.",
             {"trade": -1.0}),
    # Diplomatic: military
    Question("Military spending should be increased.",
             {"defence": 1.0}),
    Question("Our country should reduce its military and invest in diplomacy instead.",
             {"defence": -1.0}),
    # Ecological: climate
    Question("Fighting climate change should take priority over economic growth.",
             {"climate": -1.0}),
    Question("Fossil fuel subsidies should be phased out quickly, even if energy prices rise.",
             {"climate": -1.0}),
    Question("Our country should keep developing its oil, gas and coal resources.",
             {"climate": 1.0}),
    # Ecological: nature
    Question("Environmental regulations hurt businesses and cost jobs.",
             {"conservation": 1.0, "regulation": 0.4, "climate": 0.4}),
    Question("More land should be set aside as protected nature, even if it limits farming and construction.",
             {"conservation": -1.0}),
    Question("Meat should be taxed to reduce its environmental impact.",
             {"conservation": -0.6, "climate": -0.4, "regulation": -0.4}),
]

QUESTIONS += [
    # Technological: AI & automation
    Question("Artificial intelligence will do more good than harm.", {"ai": 1.0}),
    Question("The development of advanced AI should be slowed down until it is proven safe.", {"ai": -1.0}),
    # Technological: biotech & genetics
    Question("Genetically modified crops should be allowed if they are proven safe.", {"biotech": 1.0}),
    Question("Editing human genes should be banned.", {"biotech": -1.0}),
    # Technological: innovation policy
    Question("New technologies should be allowed until they are proven harmful, not banned until proven safe.",
             {"innovation": 1.0}),
    Question("Governments should regulate new technologies before they become widespread.",
             {"innovation": -1.0}),
]

# Likert scale: user input -> numeric agreement in [-1, 1]
LIKERT = {
    "1": ("Strongly disagree", -1.0),
    "2": ("Disagree", -0.5),
    "3": ("Neutral / Unsure", 0.0),
    "4": ("Agree", 0.5),
    "5": ("Strongly agree", 1.0),
}
SKIP = "s"
