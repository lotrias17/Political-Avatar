"""
Ideological axes, in two levels.

The broad axes follow 8values, plus a Development one (environment and
technology). Each is the average of a few detailed sub-axes, inspired by
smartvote's smartspider, so the avatar can reason about specific policy fields rather than just "left" or
"right".

Every sub-axis is scored in [-1, 1]: -1 is its negative pole (shown on the
left of the slider), +1 its positive pole.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SubAxis:
    key: str
    name: str
    negative: str
    positive: str


@dataclass(frozen=True)
class Axis:
    key: str
    name: str
    negative: str
    positive: str
    # Seven labels from fully negative to fully positive, 8values-style.
    tiers: tuple[str, ...]
    sub_axes: tuple[SubAxis, ...]

    def tier(self, score: float) -> str:
        """
        Label for a score from how far it leans to either pole: "Moderate"
        within 45-55%, then a stronger label every 15% (55-70, 70-85, 85-100)
        towards that pole. tiers runs from the negative extreme to the
        positive extreme, with the middle one "Moderate".
        """
        neg_pct = round((1 - score) / 2 * 100, 6)   # round off float noise at the edges
        lean = max(neg_pct, 100 - neg_pct)
        if lean <= 55:
            return self.tiers[3]
        step = 1 if lean <= 70 else 2 if lean <= 85 else 3
        return self.tiers[3 - step] if neg_pct > 50 else self.tiers[3 + step]


AXES: list[Axis] = [
    Axis("economic", "Economic", "Equality", "Markets",
         ("Communist", "Socialist", "Social", "Moderate",
          "Market", "Capitalist", "Laissez-Faire"),
         (SubAxis("regulation", "Market regulation", "Regulated", "Deregulated"),
          SubAxis("fiscal", "Fiscal policy", "Public spending", "Balanced budget"),
          SubAxis("welfare", "Welfare state", "Expanded", "Minimal"),
          SubAxis("ownership", "Ownership", "Public", "Private"))),
    Axis("civil", "Civil", "Liberty", "Authority",
         ("Anarchist", "Libertarian", "Liberal", "Moderate",
          "Statist", "Authoritarian", "Totalitarian"),
         (SubAxis("law_order", "Law & order", "Civil liberties", "Law & order"),
          SubAxis("speech", "Expression", "Free speech", "Censorship"),
          SubAxis("democracy", "Power", "Participatory", "Centralized"),
          SubAxis("territory", "Territory", "Federalist", "Unitary"))),
    Axis("societal", "Societal", "Progress", "Tradition",
         ("Revolutionary", "Very Progressive", "Progressive", "Moderate",
          "Traditional", "Very Traditional", "Reactionary"),
         (SubAxis("gender", "Gender & sexuality", "Equality", "Traditional roles"),
          SubAxis("religion", "Religion", "Secular", "Religious"),
          SubAxis("morality", "Personal morality", "Permissive", "Moralist"),
          SubAxis("nationhood", "Citizenship", "Multicultural", "Monocultural"))),
    Axis("diplomatic", "Diplomatic", "Globe", "Nation",
         ("Cosmopolitan", "Internationalist", "Peaceful", "Moderate",
          "Patriotic", "Nationalist", "Chauvinist"),
         (SubAxis("migration", "Migration", "Open", "Restrictive"),
          SubAxis("sovereignty", "Integration", "Supranational", "Sovereign"),
          SubAxis("trade", "Trade", "Free trade", "Protectionist"),
          SubAxis("defence", "Military", "Pacifist", "Militarist"))),
    # Environment and technology: how fast to grow and innovate, and how much
    # risk to nature or society to accept for it. These views cut across left
    # and right, so the axis is shown beside the compass, not in it.
    Axis("development", "Development", "Sustainability", "Growth",
         ("Deep Ecologist", "Ecologist", "Cautious", "Moderate",
          "Pro-Growth", "Productivist", "Accelerationist"),
         (SubAxis("climate", "Climate", "Climate action", "Fossil-friendly"),
          SubAxis("conservation", "Nature", "Conservation", "Development"),
          SubAxis("ai", "AI & automation", "Restrict", "Embrace"),
          SubAxis("biotech", "Biotech & genetics", "Restrict", "Embrace"),
          SubAxis("innovation", "Innovation policy", "Precautionary", "Permissionless"))),
]

AXIS_KEYS = [a.key for a in AXES]
SUB_AXES: list[SubAxis] = [s for a in AXES for s in a.sub_axes]
SUB_AXIS_KEYS = [s.key for s in SUB_AXES]
SUB_AXIS_BY_KEY = {s.key: s for s in SUB_AXES}

# Broad axes averaged into the compass's vertical; Economic is the horizontal.
# Only Civil (Liberty vs Authority), like the classic Political Compass; the
# other axes are compared one by one in "Compare with parties".
COMPASS_VERTICAL = ["civil"]
