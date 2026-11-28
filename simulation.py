"""
Simulated citizens: hundreds of random avatars voting on the example bills.

The population is drawn from opinion blocs (archetype_centres): blocs are
shared out among the parties by vote share, each starts at its party's
position and most get a twist on one axis, so blocs differ within a party
and some cut across party lines.
Settings control how many blocs there are, how tight they are (cohesion),
how far apart (polarisation) and any society-wide lean per axis (bias).

For every bill this gives:
- the citizens' vote (YES / NO / ABSTAIN shares);
- the parliament's vote, Victoria 3-style: every seated party's avatar votes
  and carries its seats ("congress vote");
- whether citizens and parliament agree (a simulated shadow parliament).

Bridging clusters (as in Pol.is): avatars are grouped by which option they
prefer on every topic (k-means), and a bill is "bridging" when every group
lands the same way (a majority of each group's votes for it, or against it),
i.e. a consensus across the divides rather than one big bloc outvoting the
rest. The number of groups (2 to MAX_CLUSTERS) is the one that separates
them best (silhouette score, on a sample); when even the best is below
MIN_SEPARATION there are no real blocs and everyone is one group. Groups are defined by preferred laws, not by compass
position, so they can overlap on the compass.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from avatar import PoliticalProfile, party_avatar
from axes import AXES, SUB_AXIS_KEYS
from bills import Baseline, bills_for
from laws import LAW_GROUPS

MAX_CLUSTERS = 10
MIN_SEPARATION = 0.1   # silhouette below this = no distinct groups
NEAR_BEST = 0.85       # prefer more groups while the silhouette stays within this of the best
SAMPLE = 150           # avatars used to choose the number of groups
MAX_AVATARS = 1000
AXIS_SUBS = {a.key: [s.key for s in a.sub_axes] for a in AXES}


@dataclass
class Citizen:
    profile: PoliticalProfile
    party: str | None          # the party closest to this citizen on the sliders


@dataclass(frozen=True)
class Settings:
    archetypes: int = 8        # opinion blocs the population is drawn from
    cohesion: float = 0.75     # 0 = loose, overlapping blocs; 1 = tight, distinct ones
    polarisation: float = 0.0  # 0 = as the parties are; 1 = blocs pushed much further apart
    bias: tuple[tuple[str, float], ...] = ()  # (broad axis, shift) applied to everyone


def archetype_centres(baseline: Baseline, settings: Settings, rng: random.Random) -> list[tuple[dict, float]]:
    """
    Opinion blocs. Blocs are shared out among the parties in proportion to
    their votes (largest remainder), and each bloc's size comes from its
    party's vote share, so the population still looks like the electorate.
    Each bloc starts at its party's position, sometimes blended a little with
    another party, and most get a twist on one broad axis, so blocs within a
    party differ and some cut across party lines. Returns (centre, weight).
    """
    voted = sorted((p for p in baseline.parties if p.votes), key=lambda p: -p.votes)
    total = sum(p.votes for p in voted)
    average = {k: sum(p.votes * p.scores[k] for p in voted) / total for k in SUB_AXIS_KEYS}
    quotas = [settings.archetypes * p.votes / total for p in voted]
    counts = [int(q) for q in quotas]
    for i in sorted(range(len(voted)), key=lambda i: quotas[i] - counts[i], reverse=True)[:settings.archetypes - sum(counts)]:
        counts[i] += 1
    blocs = []
    for party, count in zip(voted, counts):
        for _ in range(count):
            centre = dict(party.scores)
            if rng.random() < 0.3:
                other = rng.choices(voted, weights=[p.votes for p in voted])[0]
                mix = rng.uniform(0.15, 0.35)
                centre = {k: (1 - mix) * v + mix * other.scores[k] for k, v in centre.items()}
            if rng.random() < 0.75:
                axis = rng.choice(list(AXIS_SUBS))
                shift = rng.choice((-1, 1)) * rng.uniform(0.15, 0.4)
                for k in AXIS_SUBS[axis]:
                    centre[k] += shift
            # Polarisation pushes each bloc away from the national average.
            centre = {k: max(-1.0, min(1.0, average[k] + (v - average[k]) * (1 + settings.polarisation)))
                      for k, v in centre.items()}
            blocs.append((centre, party.votes / count * rng.uniform(0.7, 1.3)))
    return blocs


def population(baseline: Baseline, n: int, seed: int, settings: Settings = Settings()) -> list[Citizen]:
    rng = random.Random(seed)
    n = max(1, min(n, MAX_AVATARS))
    blocs = archetype_centres(baseline, settings, rng)
    spread = 0.04 + 0.3 * (1 - settings.cohesion)
    bias = dict(settings.bias)
    seated = [p for p in baseline.parties if p.votes]
    citizens = []
    for _ in range(n):
        centre = rng.choices([c for c, _ in blocs], weights=[w for _, w in blocs])[0]
        scores = {}
        for axis, keys in AXIS_SUBS.items():
            for k in keys:
                scores[k] = max(-1.0, min(1.0, rng.gauss(centre[k], spread) + bias.get(axis, 0.0)))
        party = min(seated, key=lambda p: sum((p.scores[k] - scores[k]) ** 2 for k in SUB_AXIS_KEYS))
        citizens.append(Citizen(PoliticalProfile(scores=scores), party.abbreviation))
    return citizens


def preference_vector(profile: PoliticalProfile) -> list[float]:
    """1 for the preferred option of every topic, 0 elsewhere (what the avatar would pick)."""
    vector = []
    for group in LAW_GROUPS:
        chosen = profile.law_position(group).option.key
        vector.extend(1.0 if o.key == chosen else 0.0 for o in group.options)
    return vector


def kmeans(points: list[list[float]], k: int, seed: int, rounds: int = 25) -> list[int]:
    """Plain k-means with k-means++ starts; returns each point's cluster."""
    rng = random.Random(seed)
    centres = [points[rng.randrange(len(points))]]
    while len(centres) < min(k, len(points)):
        d2 = [min(sum((a - b) ** 2 for a, b in zip(p, c)) for c in centres) for p in points]
        total = sum(d2)
        if not total:
            break
        centres.append(points[rng.choices(range(len(points)), weights=d2)[0]])
    labels = [0] * len(points)
    for _ in range(rounds):
        new = [min(range(len(centres)), key=lambda c: sum((a - b) ** 2 for a, b in zip(p, centres[c])))
               for p in points]
        if new == labels and _:
            break
        labels = new
        for c in range(len(centres)):
            members = [p for p, l in zip(points, labels) if l == c]
            if members:
                centres[c] = [sum(col) / len(members) for col in zip(*members)]
    # Number clusters by size, largest first, so labels are stable across runs.
    order = sorted(range(len(centres)), key=lambda c: -labels.count(c))
    rename = {c: i for i, c in enumerate(order)}
    return [rename[l] for l in labels]


def silhouette(points: list[list[float]], labels: list[int]) -> float:
    """Mean silhouette: ~1 = tight, well-separated groups; ~0 = no real structure."""
    n, k = len(points), max(labels) + 1
    dist = [[math.dist(p, q) for q in points] for p in points]
    scores = []
    for i in range(n):
        mean = {}
        for c in range(k):
            others = [dist[i][j] for j in range(n) if labels[j] == c and j != i]
            if others:
                mean[c] = sum(others) / len(others)
        if labels[i] not in mean or len(mean) < 2:
            scores.append(0.0)
            continue
        a = mean[labels[i]]
        b = min(v for c, v in mean.items() if c != labels[i])
        scores.append((b - a) / max(a, b) if max(a, b) else 0.0)
    return sum(scores) / n


def choose_groups(vectors: list[list[float]], seed: int) -> tuple[int, float]:
    """(number of groups, separation): the k in 2..MAX_CLUSTERS with the best silhouette, or 1."""
    sample = random.Random(seed).sample(vectors, min(SAMPLE, len(vectors)))
    if len(sample) < 3:
        return 1, 0.0
    scored = [(silhouette(sample, kmeans(sample, k, seed)), k)
              for k in range(2, min(MAX_CLUSTERS, len(sample) - 1) + 1)]
    best = max(score for score, _ in scored)
    if best < MIN_SEPARATION:
        return 1, round(best, 3)
    # The finest grouping that is nearly as well separated as the best one, so
    # sub-blocs show up instead of only the big left/right split.
    score, k = max((sk for sk in scored if sk[0] >= NEAR_BEST * best), key=lambda sk: sk[1])
    return k, round(score, 3)


def tally(choices: list[str], weights: list[float] | None = None) -> dict[str, float]:
    weights = weights or [1.0] * len(choices)
    out = {"YES": 0.0, "NO": 0.0, "ABSTAIN": 0.0}
    for c, w in zip(choices, weights):
        out[c] += w
    return out


def passes(votes: dict[str, float]) -> bool:
    """Simple majority of the votes cast (abstentions don't count)."""
    return votes["YES"] > votes["NO"]


def simulate(baseline: Baseline, n: int = 500, seed: int = 1, settings: Settings = Settings()) -> dict:
    citizens = population(baseline, n, seed, settings)
    vectors = [preference_vector(c.profile) for c in citizens]
    k, separation = choose_groups(vectors, seed)
    labels = kmeans(vectors, k, seed) if k > 1 else [0] * len(citizens)
    k = max(labels) + 1

    clusters = []
    for c in range(k):
        members = [ct for ct, l in zip(citizens, labels) if l == c]
        positions = [m.profile.compass_position() for m in members]
        parties = {}
        for m in members:
            if m.party:
                parties[m.party] = parties.get(m.party, 0) + 1
        clusters.append({
            "id": c, "size": len(members),
            "x": sum(x for x, _ in positions) / len(positions),
            "y": sum(y for _, y in positions) / len(positions),
            "parties": sorted(parties.items(), key=lambda kv: -kv[1])[:3],
        })

    seated = [p for p in baseline.parties if p.seats]
    party_avatars = {p.abbreviation: party_avatar(p, baseline) for p in seated}
    bills = []
    for bill in bills_for(baseline):
        choices = [c.profile.vote_on(bill, baseline).choice for c in citizens]
        by_party = [{"abbreviation": p.abbreviation, "seats": p.seats,
                     "choice": party_avatars[p.abbreviation].vote_on(bill, baseline).choice} for p in seated]
        parliament = tally([b["choice"] for b in by_party], [b["seats"] for b in by_party])
        citizens_votes = tally(choices)
        by_cluster = [tally([ch for ch, l in zip(choices, labels) if l == c]) for c in range(k)]
        majorities = {passes(v) for v in by_cluster if v["YES"] + v["NO"]}
        bills.append({
            "bill": bill, "citizens": citizens_votes, "citizensPass": passes(citizens_votes),
            "parliament": parliament, "parliamentPass": passes(parliament), "byParty": by_party,
            "byCluster": by_cluster,
            # Every group lands the same way: a cross-divide majority for (or against) the bill.
            "bridging": len(majorities) == 1 and len(by_cluster) > 1,
        })

    result = {
        "n": len(citizens), "seed": seed, "clusters": clusters, "bills": bills,
        "separation": separation,
        # How many avatars were built around each party (electorate only).
        "partyCounts": {p: sum(1 for c in citizens if c.party == p) for p in {c.party for c in citizens if c.party}},
        # Every slider of every avatar (in SUB_AXIS_KEYS order), to plot any two axes.
        "avatars": [{"v": [round(c.profile.scores[k], 2) for k in SUB_AXIS_KEYS], "cluster": l}
                    for c, l in zip(citizens, labels)],
        # Each cluster's mean preference vector, to place the user (see locate).
        "centres": [[sum(col) / labels.count(c) for col in zip(*[v for v, l in zip(vectors, labels) if l == c])]
                    for c in range(k)],
    }
    return result


def locate(result: dict, you: PoliticalProfile) -> dict:
    """Your position, and your group: the cluster whose preferred options are closest to yours."""
    mine = preference_vector(you)
    return {"v": [round(you.scores[k], 2) for k in SUB_AXIS_KEYS],
            "cluster": min(range(len(result["centres"])), key=lambda c: math.dist(mine, result["centres"][c]))}
