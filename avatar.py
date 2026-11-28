"""
The political avatar.

Two layers:
1. Sliders: sub-axis scores in [-1, 1] from the quiz or an ideology. They are the
   prior that fills in everything the user hasn't stated explicitly.
2. Positions ("laws" in the code): a stance from -2 (strongly disapprove) to +2 (strongly endorse)
   on every option of every law group, inferred from the sliders unless the
   user set it, plus a salience (how much the user cares about the group) and a
   delegation mode (how much the avatar may decide alone).

The avatar votes on bills relative to the status quo: a bill gets YES when it
moves the law somewhere the user likes more than the current law, even if the
destination isn't the user's ideal.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

from axes import AXES, COMPASS_VERTICAL, SUB_AXIS_KEYS
from bills import Baseline, Bill, Move, Party
from laws import LAW_GROUP_BY_KEY, LAW_GROUPS, LawGroup, LawOption
from ideologies import IDEOLOGIES, Ideology
from questions import QUESTIONS
from scoring import score


STANCE_LABELS = {
    2: "Strongly endorse",
    1: "Endorse",
    0: "Neutral",
    -1: "Disapprove",
    -2: "Strongly disapprove",
}

DEFAULT_SALIENCE = 3            # 1 = barely care, 5 = top priority
SALIENCE_RANGE = range(1, 6)

# How much the avatar may decide alone for a law group, from least to most
# restrictive. A bill touching several groups uses the most restrictive mode.
DELEGATION_MODES = ("auto", "copilot", "manual")
DELEGATION_LABELS = {
    "auto": "Auto-vote",
    "copilot": "Co-pilot (drafts, you approve)",
    "manual": "Manual only",
}
DEFAULT_DELEGATION = "copilot"

# Each broad axis counts equally in comparisons, its weight split among its
# sub-axes, so an axis with five sub-axes doesn't outweigh one with two.
AXIS_WEIGHT = {s.key: 1 / (len(AXES) * len(axis.sub_axes))
               for axis in AXES for s in axis.sub_axes}

# Sliders near 0 still count a little; strong opinions count more.
CONVICTION_FLOOR = 0.1


# Share of the similarity score given to leaning with similar strength; the
# rest is pure direction. Tuned with tests/test_matching.py.
STRENGTH_SHARE = 0.4

# Learning from votes (PoliticalProfile.record_vote). An override shifts the
# avatar's inferred stances just enough that it would have voted like the user,
# overshooting the abstain threshold by FLIP_MARGIN. When a later override
# points the same way on a slider (net, over the log), that slider drifts by
# DRIFT_STEP, scaled by how much the topic depends on it.
FLIP_MARGIN = 0.1
DRIFT_STEP = 0.05
VOTE_ORDER = ("NO", "ABSTAIN", "YES")

# Each of your dealbreakers a party is on the wrong side of multiplies its
# match by this.
DEALBREAKER_PENALTY = 0.8

# Total "care points" (salience budget): a topic at salience n costs n²
# points. The default (3 on every topic) leaves 25% headroom, enough to make a
# handful of topics top priorities; past that, raising one means lowering
# others. Enforced in the interface.
SALIENCE_BUDGET = round(DEFAULT_SALIENCE ** 2 * len(LAW_GROUPS) * 1.1)

# Confidence per topic (PoliticalProfile.confidence), and the levels shown.
CONFIDENCE_HIGH, CONFIDENCE_LOW = 0.7, 0.4
ANSWERS_FOR_FULL_COVERAGE = 4   # quiz answers touching a topic's sliders


def directional_similarity(u: list[float], p: list[float], w: list[float]) -> float:
    """
    Similarity in [0, 1] of two deviations from the national average:
    mostly direction (weighted cosine, 50% = unrelated), with STRENGTH_SHARE of
    the score for similar strength. A zero deviation has no direction and
    scores 50%.
    """
    nu = math.sqrt(sum(wi * ui * ui for wi, ui in zip(w, u)))
    np_ = math.sqrt(sum(wi * pi * pi for wi, pi in zip(w, p)))
    if nu < 1e-9 or np_ < 1e-9:
        return 0.5
    cos = sum(wi * ui * pi for wi, ui, pi in zip(w, u, p)) / (nu * np_)
    strength = 1 - abs(nu - np_) / (nu + np_)
    return (cos + 1) / 2 * (1 - STRENGTH_SHARE + STRENGTH_SHARE * strength)


# A bill whose score is closer to zero than this, times the bill's size (its
# largest move strength), makes the avatar abstain. Scores are in stance
# units: a full switch from a Neutral to an Endorse option scores 1.0. Scaling
# by size means a small step in a direction you like still gets YES.
ABSTAIN_THRESHOLD = 0.2


def abstain_threshold(bill: Bill) -> float:
    return ABSTAIN_THRESHOLD * max(m.strength for m in bill.moves)


def stance_label(value: float) -> str:
    return STANCE_LABELS[max(-2, min(2, round(value)))]


@dataclass
class LawPosition:
    group: LawGroup
    option: LawOption           # the option the avatar prefers
    stances: list[tuple[LawOption, float, str]]  # option, stance, "you"/"inferred"; catalog order
    stated: bool                # whether the user set any stance in this group


@dataclass
class MoveEvaluation:
    move: Move
    current: LawOption
    target: LawOption
    current_stance: float
    target_stance: float
    contribution: float         # salience-weighted change in stance


@dataclass
class BillVote:
    bill: Bill
    choice: str                 # "YES", "NO" or "ABSTAIN"
    score: float                # weighted improvement over the status quo
    mode: str                   # delegation mode that applies
    moves: list[MoveEvaluation]
    red_lines: list[str] = field(default_factory=list)  # dealbreaker groups the bill makes worse
    cost: float = 0.0           # yearly net cost to the state, % of GDP (budget.py)
    cost_effect: float = 0.0    # how much that cost changed the score


@dataclass
class PartyMatch:
    party: Party
    total: float                # mean of the two scores below, in [0, 1]
    values: float               # closeness on the sub-axis sliders
    laws: float                 # how much you endorse the party's preferred laws
    red_lines: list[str] = field(default_factory=list)  # your dealbreakers the party is on the wrong side of


# --------------------------------------------------------------------------- #
# Profile
# --------------------------------------------------------------------------- #

def _pct_split(score: float) -> tuple[float, float]:
    neg = round((1 - score) / 2 * 100, 1)
    return neg, round(100 - neg, 1)


@dataclass
class PoliticalProfile:
    scores: dict[str, float]                       # sub-axis key -> [-1, 1]
    answers: list[float | None] = field(default_factory=list)
    ideology: str | None = None                    # ideology the profile started from
    question_set: str = "core"                     # "core", "extended" or "adaptive" quiz
    # Law group key -> {option key -> stance in -2..2} set explicitly by the user.
    law_stances: dict[str, dict[str, int]] = field(default_factory=dict)
    salience: dict[str, int] = field(default_factory=dict)      # group key -> 1..5
    delegation: dict[str, str] = field(default_factory=dict)    # group key -> mode
    # Red-line topics (group keys): a bill making one worse gets NO whatever
    # else it contains, and parties on the wrong side lose match points.
    dealbreakers: list[str] = field(default_factory=list)
    # Group key -> {option key -> adjustment added to the inferred stance},
    # learned from the user's votes; always the sum of vote_log's stance_deltas.
    learned: dict[str, dict[str, float]] = field(default_factory=dict)
    # Votes the user cast on bills, oldest first (see record_vote).
    vote_log: list[dict] = field(default_factory=list)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @classmethod
    def from_ideology(cls, ideology: Ideology) -> "PoliticalProfile":
        """Start from an ideology: its sliders, and its defining laws endorsed."""
        return cls(scores=ideology.scores(), ideology=ideology.name,
                   law_stances={g: {o: 2} for g, o in ideology.laws.items()})

    # --- sliders ----------------------------------------------------------

    def broad_scores(self) -> dict[str, float]:
        return {
            axis.key: round(sum(self.scores[s.key] for s in axis.sub_axes)
                            / len(axis.sub_axes), 3)
            for axis in AXES
        }

    def sliders(self) -> dict[str, dict]:
        """Each broad axis and its sub-axes as 8values-style percentage splits."""
        broad = self.broad_scores()
        result = {}
        for axis in AXES:
            neg, pos = _pct_split(broad[axis.key])
            result[axis.key] = {
                axis.negative: neg,
                axis.positive: pos,
                "label": axis.tier(broad[axis.key]),
                "sub_axes": {
                    s.key: dict(zip((s.negative, s.positive),
                                    _pct_split(self.scores[s.key])))
                    for s in axis.sub_axes
                },
            }
        return result

    def slider_weights(self) -> dict[str, float]:
        """Per-sub-axis weight: equal broad axes, scaled by how strongly the user holds it."""
        return {k: AXIS_WEIGHT[k] * (CONVICTION_FLOOR + abs(self.scores[k]))
                for k in SUB_AXIS_KEYS}

    def compass_position(self) -> tuple[float, float]:
        """
        (economic, social) in [-1, 1] for the 2-axis compass. Social is the mean
        of the COMPASS_VERTICAL axes (just Civil: Liberty -1, Authority +1).
        The other axes are shown separately (Development strip, "Compare with
        parties").
        """
        broad = self.broad_scores()
        return broad["economic"], sum(broad[k] for k in COMPASS_VERTICAL) / len(COMPASS_VERTICAL)

    def closest_ideologies(self, n: int = 3, catalogue: list[Ideology] | None = None) -> list[tuple[Ideology, float]]:
        """
        The n nearest ideologies (of the whole catalogue by default), scored
        1 - weighted RMS distance: in [-1, 1], 1 = identical, -1 = every
        slider at the opposite end.
        """
        w = self.slider_weights()
        total = sum(w.values())
        ranked = []
        for ideology in catalogue or IDEOLOGIES:
            ref = ideology.scores()
            msd = sum(w[k] * (self.scores[k] - ref[k]) ** 2 for k in SUB_AXIS_KEYS) / total
            ranked.append((ideology, 1 - math.sqrt(msd)))
        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked[:n]

    # --- positions (law matrix) -------------------------------------------------------

    def inferred_stance(self, group: LawGroup, option: LawOption) -> float:
        """
        Stance in [-2, 2] derived from the sliders: +2 when the user sits exactly
        on the option's ideal point, 0 at a weighted RMS distance of 1, -2 at 2
        (axis weights from the law group). Options that are never inferred are
        strongly disapproved; options gated on authoritarianism (min_civil)
        are at best Disapprove unless the user's Civil axis reaches the gate.
        """
        if not option.inferable:
            return option.default_stance
        keys = group.sub_axes
        weights = [group.weight(k) for k in keys]
        msd = sum(w * (self.scores[k] - option.position[k]) ** 2
                  for w, k in zip(weights, keys)) / sum(weights)
        stance = max(-2.0, min(2.0, 2 - 2 * math.sqrt(msd)))
        if option.min_civil is not None and self.broad_scores()["civil"] < option.min_civil:
            stance = min(stance, -1.0)
        if any(self.scores[k] < v for k, v in option.requires.items()):
            stance = min(stance, -1.0)
        if any(self.scores[k] > v for k, v in option.below.items()):
            stance = min(stance, -1.0)
        learned = self.learned.get(group.key, {}).get(option.key, 0.0)
        return max(-2.0, min(2.0, stance + learned))

    def stance(self, group: LawGroup, option: LawOption) -> tuple[float, str]:
        """Stance in [-2, 2] and its source: "you", "learned" (from votes) or "inferred"."""
        stated = self.law_stances.get(group.key, {})
        if option.key in stated:
            return float(stated[option.key]), "you"
        learned = self.learned.get(group.key, {}).get(option.key)
        return self.inferred_stance(group, option), "learned" if learned else "inferred"

    def law_position(self, group: LawGroup) -> LawPosition:
        rows = [(o, *self.stance(group, o)) for o in group.options]
        # Non-inferable options are only candidates once the user rated them.
        # On equal stances an option the user rated wins over an inferred one;
        # ties between equal stated stances are broken by the sliders.
        candidates = [r for r in rows if r[0].inferable or r[2] == "you"]
        best = max(candidates, key=lambda r: (r[1], r[2] == "you", self.inferred_stance(group, r[0])))
        return LawPosition(group, best[0], rows, bool(self.law_stances.get(group.key)))

    def value_examples(self, axis_key: str, n: int = 3) -> list[tuple[LawGroup, LawOption, LawOption, bool]]:
        """
        Practical examples of where you stand on a broad axis: law topics that
        mostly turn on that axis, with the option you prefer and the option at
        the other end of the axis you'd rather not have. Returns up to n
        (group, preferred, rejected, stated) tuples, most telling first: topics
        you care more about, whose preferred option leans further your way.
        Topics where your preferred option doesn't lean your way are skipped.
        """
        axis = next(a for a in AXES if a.key == axis_key)
        keys = {s.key for s in axis.sub_axes}
        lean = self.broad_scores()[axis_key]
        direction = 1 if lean >= 0 else -1
        ranked = []
        for group in LAW_GROUPS:
            on_axis = [k for k in group.sub_axes if k in keys]
            if not on_axis:
                continue
            share = sum(group.weight(k) for k in on_axis) / sum(group.weight(k) for k in group.sub_axes)
            if share < 0.5:
                continue

            def side(option: LawOption) -> float:
                return direction * sum(option.position[k] for k in on_axis) / len(on_axis)

            position = self.law_position(group)
            mine = side(position.option)
            if mine <= 0.1:
                continue
            options = [o for o in group.options if o.inferable]
            rejected = min(options, key=side)
            if rejected is position.option or side(rejected) >= mine:
                continue
            ranked.append((self.salience_of(group) * share * mine, group, position.option, rejected, position.stated))
        ranked.sort(key=lambda r: r[0], reverse=True)
        return [r[1:] for r in ranked[:n]]

    def law_positions(self) -> list[LawPosition]:
        return [self.law_position(g) for g in LAW_GROUPS]

    def set_stance(self, group: LawGroup, option: LawOption, value: int) -> None:
        assert value in STANCE_LABELS
        self.law_stances.setdefault(group.key, {})[option.key] = value

    def reset_group(self, group: LawGroup) -> None:
        if group.key in self.dealbreakers:
            self.dealbreakers.remove(group.key)
        self.law_stances.pop(group.key, None)
        self.salience.pop(group.key, None)
        self.delegation.pop(group.key, None)

    def salience_of(self, group: LawGroup) -> int:
        return self.salience.get(group.key, DEFAULT_SALIENCE)

    def delegation_of(self, group: LawGroup) -> str:
        return self.delegation.get(group.key, DEFAULT_DELEGATION)

    # --- bills ------------------------------------------------------------

    def vote_on(self, bill: Bill, baseline: Baseline) -> BillVote:
        """
        Score a bill by how much it improves on the status quo:
        sum over moves of salience * strength * (stance(target) - stance(status quo)),
        divided by the total salience of the groups it touches. The status quo
        stance blends the options the law really sits between (see
        Baseline.status_quo: part of the way to another option, or only partly
        enforced).
        """
        evaluations = []
        total_salience = 0
        for move in bill.moves:
            group = LAW_GROUP_BY_KEY[move.group]
            current = group.option(baseline.laws[group.key])
            target = group.option(move.target)
            cur_stance = sum(w * self.stance(group, group.option(o))[0] for o, w in baseline.status_quo(group.key))
            tgt_stance, _ = self.stance(group, target)
            salience = self.salience_of(group)
            total_salience += salience
            evaluations.append(MoveEvaluation(
                move, current, target, cur_stance, tgt_stance,
                salience * move.strength * (tgt_stance - cur_stance)))

        score = sum(e.contribution for e in evaluations) / total_salience
        # The bill's budget impact counts against it, more for budget-minded users.
        from budget import bill_cost, cost_penalty
        cost = bill_cost(bill, baseline.laws)
        cost_effect = cost_penalty(cost, self.scores["fiscal"])
        score += cost_effect
        red_lines = [e.move.group for e in evaluations
                     if e.move.group in self.dealbreakers and e.target_stance < e.current_stance]
        if red_lines:
            choice = "NO"  # a dealbreaker outweighs everything else in the bill
        elif score > abstain_threshold(bill):
            choice = "YES"
        elif score < -abstain_threshold(bill):
            choice = "NO"
        else:
            choice = "ABSTAIN"
        mode = max((self.delegation_of(LAW_GROUP_BY_KEY[m.group]) for m in bill.moves),
                   key=DELEGATION_MODES.index)
        return BillVote(bill, choice, score, mode, evaluations, red_lines, cost, round(cost_effect, 3))

    # --- learning from votes ----------------------------------------------

    def recorded_vote(self, bill: Bill, baseline: Baseline) -> dict | None:
        """The user's vote on this bill in this country, if any."""
        return next((e for e in self.vote_log
                     if e["bill"] == bill.title and e["country"] == baseline.country), None)

    def record_vote(self, bill: Bill, baseline: Baseline, choice: str | None) -> dict | None:
        """
        Record the user's own vote on a bill and learn from it. A vote already
        recorded for the bill is undone first; choice None just undoes it.

        Agreeing with the avatar is logged as an approval and changes nothing.
        Disagreeing (an override) shifts the avatar's inferred stances on the
        options the bill moves between - never the user's own ratings - by the
        smallest equal amount that makes the avatar vote like the user. If a
        slider was pushed the same way by an earlier override too, it drifts
        by DRIFT_STEP. Returns the log entry, which records every change so it
        can be undone.
        """
        previous = self.recorded_vote(bill, baseline)
        if previous is not None:
            self.undo_vote(self.vote_log.index(previous))
        if choice is None:
            return None
        if choice not in VOTE_ORDER:
            raise ValueError(f"unknown vote {choice!r}")
        before = self.vote_on(bill, baseline)
        entry = {
            "bill": bill.title, "country": baseline.country, "avatar": before.choice, "you": choice,
            "date": datetime.now(timezone.utc).isoformat(),
            "groups": [m.group for m in bill.moves],
            "directions": {}, "stance_deltas": {}, "slider_deltas": {},
        }
        if choice != before.choice:
            self._learn_stances(bill, baseline, choice, entry)
            self._drift_sliders(bill, baseline, choice, before.choice, entry)
        self.vote_log.append(entry)
        return entry

    def undo_vote(self, index: int) -> None:
        """Remove a logged vote and reverse everything it changed."""
        entry = self.vote_log.pop(index)
        for group, deltas in entry["stance_deltas"].items():
            for option, delta in deltas.items():
                value = self.learned.get(group, {}).get(option, 0.0) - delta
                self._set_learned(group, option, value)
        for key, delta in entry["slider_deltas"].items():
            self.scores[key] = max(-1.0, min(1.0, self.scores[key] - delta))

    def _set_learned(self, group: str, option: str, value: float) -> None:
        if abs(value) < 1e-9:
            self.learned.get(group, {}).pop(option, None)
            if not self.learned.get(group):
                self.learned.pop(group, None)
        else:
            self.learned.setdefault(group, {})[option] = value

    def _learn_stances(self, bill: Bill, baseline: Baseline, choice: str, entry: dict) -> None:
        margin = abstain_threshold(bill) + FLIP_MARGIN * max(m.strength for m in bill.moves)
        goal = {"YES": margin, "NO": -margin, "ABSTAIN": 0.0}[choice]
        total_salience = sum(self.salience_of(LAW_GROUP_BY_KEY[m.group]) for m in bill.moves)
        # The score is linear in the stances: raising a target option's stance
        # by d (or lowering the current one's) adds weight * d to it. Spread
        # the change equally over every adjustable stance; repeat for stances
        # that hit the -2..2 limits.
        for _ in range(3):
            gap = goal - self.vote_on(bill, baseline).score
            if abs(gap) < 1e-6:
                return
            slots = []
            for move in bill.moves:
                group = LAW_GROUP_BY_KEY[move.group]
                weight = self.salience_of(group) * move.strength / total_salience
                # The target counts fully; each status-quo option by its share of the status quo.
                sides = [(move.target, 1.0)] + [(o, -w) for o, w in baseline.status_quo(group.key)]
                for option_key, coefficient in sides:
                    option, sign = group.option(option_key), (1 if coefficient > 0 else -1)
                    if option_key == move.target and coefficient < 0:
                        continue
                    if not option.inferable or self.stance(group, option)[1] == "you":
                        continue
                    room = 2.0 - self.inferred_stance(group, option) if sign * gap > 0 \
                        else self.inferred_stance(group, option) + 2.0
                    if room > 1e-6:
                        slots.append((group, option, sign, weight * abs(coefficient)))
            if not slots:
                return
            step = gap / sum(w for *_, w in slots)
            for group, option, sign, _ in slots:
                old = self.inferred_stance(group, option)
                current = self.learned.get(group.key, {}).get(option.key, 0.0)
                applied = max(-2.0, min(2.0, old + sign * step)) - old
                self._set_learned(group.key, option.key, current + applied)
                deltas = entry["stance_deltas"].setdefault(group.key, {})
                deltas[option.key] = deltas.get(option.key, 0.0) + applied

    def _drift_sliders(self, bill: Bill, baseline: Baseline, choice: str, avatar: str, entry: dict) -> None:
        # +1 if the user likes the bill more than the avatar did, -1 if less.
        keener = 1 if VOTE_ORDER.index(choice) > VOTE_ORDER.index(avatar) else -1
        for move in bill.moves:
            group = LAW_GROUP_BY_KEY[move.group]
            current, target = group.option(baseline.laws[group.key]), group.option(move.target)
            for key in group.sub_axes:
                gap = target.position[key] - current.position[key]
                if abs(gap) < 0.05:
                    continue
                direction = keener * (1 if gap > 0 else -1)
                entry["directions"][key] = direction
                earlier = sum(e["directions"].get(key, 0) for e in self.vote_log)
                if earlier * direction > 0:  # an earlier override already pushed this way
                    delta = direction * DRIFT_STEP * group.weight(key) / max(group.weight(k) for k in group.sub_axes)
                    new = max(-1.0, min(1.0, self.scores[key] + delta))
                    if new != self.scores[key]:
                        entry["slider_deltas"][key] = entry["slider_deltas"].get(key, 0.0) + new - self.scores[key]
                        self.scores[key] = new

    def confidence(self, group: LawGroup) -> float:
        """
        How sure the avatar is about this topic, in [0, 1]: high when you rated
        options yourself or approved its votes here; lower when it is inferred
        from few quiz answers, when its top two options are close, or when you
        overrode its votes here.
        """
        position = self.law_position(group)
        if position.stated:
            value = 0.9
        else:
            if self.answers:
                from questions_extended import EXTENDED_QUESTIONS
                questions = QUESTIONS if self.question_set == "core" else EXTENDED_QUESTIONS
                touching = sum(1 for q, a in zip(questions, self.answers)
                               if a is not None and any(k in q.weights for k in group.sub_axes))
                coverage = min(1.0, touching / ANSWERS_FOR_FULL_COVERAGE)
            else:
                coverage = 0.4  # started from an ideology: a deliberate but generic choice
            stances = sorted((s for o, s, _ in position.stances if o.inferable), reverse=True)
            margin = min(1.0, stances[0] - stances[1]) if len(stances) > 1 else 1.0
            value = 0.15 + 0.45 * coverage + 0.4 * margin
        for e in self.vote_log:
            if group.key in e["groups"]:
                value += 0.1 if e["you"] == e["avatar"] else -0.15
        return max(0.0, min(1.0, value))

    def suggested_delegation(self, group: LawGroup) -> str:
        """Top priority: decide yourself; confident and low priority: let the avatar vote."""
        if self.salience_of(group) >= 5:
            return "manual"
        if self.confidence(group) >= CONFIDENCE_HIGH and self.salience_of(group) <= 2:
            return "auto"
        return "copilot"

    # --- parties ----------------------------------------------------------

    def party_matches(self, baseline: Baseline) -> list[PartyMatch]:
        """
        How much the user identifies with each party. Seated parties come
        first, each block sorted best first.

        Both the user and every party are measured as a deviation from the
        national average (the vote-weighted mean of all parties), then
        compared with directional_similarity, so what matters is leaning the
        same way as a party relative to the country, not raw closeness:
        - values: on the sub-axis sliders, weighted by slider_weights;
        - laws: on the stance for every option of every law group, weighted by
          salience (double where the user stated stances); groups where every
          party prefers the same option are skipped, since they don't
          distinguish anyone.
        Axes a hand-estimated party has no known position on are set to the
        national average when the baseline loads, so they carry no direction.
        """
        voted = [p for p in baseline.parties if p.votes]
        total_votes = sum(p.votes for p in voted)
        avatars = {p.abbreviation: party_avatar(p, baseline) for p in baseline.parties}

        # Values: national average and weights.
        keys = SUB_AXIS_KEYS
        average = {k: sum(p.votes * p.scores[k] for p in voted) / total_votes for k in keys}
        slider_w = self.slider_weights()
        w_values = [slider_w[k] for k in keys]
        user_values = [self.scores[k] - average[k] for k in keys]

        # Laws: every party's stance on every option, and the national average.
        stances = {abbr: {(g.key, o.key): av.stance(g, o)[0] for g in LAW_GROUPS for o in g.options}
                   for abbr, av in avatars.items()}
        cells, w_laws, user_laws = [], [], []
        for group in LAW_GROUPS:
            preferred = {avatars[p.abbreviation].law_position(group).option.key for p in voted}
            if len(preferred) == 1:
                continue
            weight = self.salience_of(group) * (2 if self.law_stances.get(group.key) else 1)
            for option in group.options:
                cell = (group.key, option.key)
                avg = sum(p.votes * stances[p.abbreviation][cell] for p in voted) / total_votes
                cells.append((cell, avg))
                w_laws.append(weight / len(group.options))
                user_laws.append(self.stance(group, option)[0] - avg)

        matches = []
        for party in baseline.parties:
            values = directional_similarity(
                user_values, [party.scores[k] - average[k] for k in keys], w_values)
            laws = directional_similarity(
                user_laws, [stances[party.abbreviation][cell] - avg for cell, avg in cells], w_laws)
            # Red lines: the party prefers an option you disapprove of on a dealbreaker topic.
            crossed = [g for g in self.dealbreakers
                       if self.stance(LAW_GROUP_BY_KEY[g], avatars[party.abbreviation].law_position(
                           LAW_GROUP_BY_KEY[g]).option)[0] <= -1]
            total = (values + laws) / 2 * DEALBREAKER_PENALTY ** len(crossed)
            matches.append(PartyMatch(party, total, values, laws, crossed))
        matches.sort(key=lambda m: (m.party.seats > 0, m.total), reverse=True)
        return matches

    # --- persistence ------------------------------------------------------

    def to_json(self) -> str:
        data = asdict(self)
        # Derived values, saved for convenience and ignored on load.
        data["broad_scores"] = self.broad_scores()
        data["sliders"] = self.sliders()
        data["laws"] = {p.group.key: p.option.key for p in self.law_positions()}
        return json.dumps(data, indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, data: str) -> "PoliticalProfile":
        fields = json.loads(data)
        for derived in ("broad_scores", "sliders", "laws"):
            fields.pop(derived, None)
        if "preset" in fields:  # profiles saved before the ideology catalogue
            fields["ideology"] = fields.pop("preset")
        # Profiles saved before stances existed stored one chosen option per group.
        for group_key, option_key in fields.pop("law_overrides", {}).items():
            fields.setdefault("law_stances", {}).setdefault(group_key, {})[option_key] = 2
        # Nationality Law was merged into Citizenship (whose old "Multicultural" option is gone).
        for name in ("law_stances", "learned", "salience", "delegation"):
            table = fields.get(name, {})
            if "nationality_law" in table:
                old = table.pop("nationality_law")
                if isinstance(old, dict):
                    table.setdefault("citizenship", {}).update(old)
                else:
                    table.setdefault("citizenship", old)
        fields["dealbreakers"] = ["citizenship" if g == "nationality_law" else g for g in fields.get("dealbreakers", [])]
        # Welfare's "Old Age Pension" became "Social Insurance" (pensions are their own topic).
        for name in ("law_stances", "learned"):
            welfare = fields.get(name, {}).get("welfare", {})
            if "old_age_pension" in welfare:
                welfare.setdefault("social_insurance", welfare.pop("old_age_pension"))
            for group_key, old, new in (("internal_security", "guaranteed_liberties", "national_investigation_agency"),
                                        ("internal_security", "accountable_security_agencies", "national_investigation_agency"),
                                        ("internal_security", "minimal_security_services", "minimal_national_police"),
                                        ("policing", "dedicated_police", "local_police")):
                table = fields.get(name, {}).get(group_key, {})
                if old in table:
                    table.setdefault(new, table.pop(old))
        for name in ("law_stances", "learned"):
            table = fields.get(name, {})
            for group_key in list(table):
                if group_key not in LAW_GROUP_BY_KEY:
                    table.pop(group_key)
                    continue
                valid = {o.key for o in LAW_GROUP_BY_KEY[group_key].options}
                table[group_key] = {k: v for k, v in table[group_key].items() if k in valid}
        return cls(**fields)


# Which CHES dissent rating stands for internal disagreement on each sub-axis.
# Sub-axes without a matching question use the mean of all four ratings.
DISSENT_OF: dict[str, tuple[str, ...]] = {
    **{k: ("economy",) for k in ("regulation", "fiscal", "welfare", "ownership")},
    **{k: ("social",) for k in ("law_order", "speech", "democracy", "territory",
                                "gender", "religion", "morality")},
    "nationhood": ("social", "immigration"),
    "migration": ("immigration",),
    "sovereignty": ("eu",),
}
DEFAULT_DISSENT = 2.2   # roughly the median CHES rating, for parties without data
RANGE_BASE, RANGE_PER_DISSENT = 0.05, 0.07  # half-range on a slider = base + per point of dissent
# Big catch-all parties hold a wider range of views than small ones with the
# same CHES dissent: the half-range is multiplied by SIZE_MIN + SIZE_PER_ROOT *
# sqrt(vote share), e.g. x0.76 at 1% of the vote, x1.0 at 6%, x1.5 at 30%.
SIZE_MIN, SIZE_PER_ROOT = 0.6, 1.6
RANGE_MAX = 0.6


def vote_share(party: Party, baseline: Baseline | None) -> float | None:
    if baseline is None:
        return None
    total = sum(p.votes or 0 for p in baseline.parties)
    return (party.votes or 0) / total if total else None


def party_half_ranges(party: Party, baseline: Baseline | None = None) -> dict[str, float]:
    """
    How far, per sub-axis, members of the party spread either side of its
    position: from CHES internal dissent, scaled by party size when the
    baseline (for the vote share) is given.
    """
    dissent = party.dissent or {}
    share = vote_share(party, baseline)
    size = 1.0 if share is None else SIZE_MIN + SIZE_PER_ROOT * math.sqrt(share)
    ranges = {}
    for key in SUB_AXIS_KEYS:
        names = DISSENT_OF.get(key, ("economy", "social", "eu", "immigration"))
        values = [dissent.get(n, DEFAULT_DISSENT) for n in names]
        ranges[key] = round(min(RANGE_MAX, size * (RANGE_BASE + RANGE_PER_DISSENT * sum(values) / len(values))), 3)
    return ranges


def party_range(party: Party, baseline: Baseline | None = None, members: int = 300) -> list[tuple[float, float]]:
    """
    Outline on the compass of the positions a party holds internally.

    Each sub-axis gets a half-range from the party's internal dissent. Members
    are simulated as factions that vary along each broad axis as a whole
    (someone more market-friendly is so on every economic slider), sampled
    with a seed per party so the shape is stable, and the outline is the
    convex hull of their compass positions.
    """
    half_range = party_half_ranges(party, baseline)
    rng = random.Random(party.abbreviation)
    points = []
    for _ in range(members):
        scores = {}
        for axis in AXES:
            u = rng.uniform(-1, 1)
            for s in axis.sub_axes:
                scores[s.key] = max(-1.0, min(1.0, party.scores[s.key] + u * half_range[s.key]))
        points.append(PoliticalProfile(scores=scores).compass_position())
    return convex_hull(points)


def convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Andrew's monotone chain; returns the hull counter-clockwise, rounded."""
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def party_avatar(party: Party, baseline: Baseline | None = None) -> PoliticalProfile:
    """
    A party as an avatar: its scores, plus its explicitly known laws endorsed.
    Given the country's baseline, it also learns from how the real party voted
    on real bills (bills.REAL_BILLS), exactly as a user's avatar learns from
    their votes, so the avatar reproduces those votes.
    """
    avatar = PoliticalProfile(
        scores=dict(party.scores),
        law_stances={group: {option: 2} for group, option in party.laws.items()},
    )
    if baseline is not None:
        from bills import REAL_BILLS, bills_for
        for bill in bills_for(baseline):
            real = (bill.details or {}).get("real_vote")
            if bill in REAL_BILLS and real:
                choice = next((c for c in ("YES", "NO", "ABSTAIN") if party.abbreviation in real.get(c, [])), None)
                if choice:
                    avatar.record_vote(bill, baseline, choice)
    return avatar


def score_answers(answers: list[float | None], questions: list | None = None,
                  question_set: str = "core") -> PoliticalProfile:
    """
    Turn per-question agreement values (None = skipped) into sub-axis scores
    with scoring.score: balanced-keying mean for the core quiz, model-based for
    the extended quiz (see scoring.py and scripts/evaluate_scoring.py).
    """
    questions = QUESTIONS if questions is None else questions
    if question_set == "adaptive":  # extended statements, scored per slider by adaptive.py
        from adaptive import score_adaptive
        scores = score_adaptive(answers)
    else:
        scores = score(questions, answers)
    return PoliticalProfile(scores=scores, answers=list(answers), question_set=question_set)
