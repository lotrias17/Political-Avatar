"""
Local web server for the graphical interface (web/).

Serves the built React app from web/dist and a small JSON API over the Python
engine. It is stateless: the browser keeps the profile and sends it with every
request, so edits in the UI are just changes to that JSON.

    Every endpoint accepts ?lang=pt-PT or ?lang=es-PE (default English) and
    returns its content translated (see i18n.py and locales/), and
    ?country=portugal or ?country=peru (a file in baselines/; default Portugal)
    for the parties, current laws and bills it compares against.

    GET  /api/meta                  axes, ideologies, law groups, stance labels, ...
    GET  /api/questions?set=core    statements of a question set ("core" or "extended")
    POST /api/score                 {"set", "answers"}           -> profile
    POST /api/ideology              {"name"}                     -> profile
    POST /api/results               {"profile"}                  -> everything the UI shows
    GET  /api/methodology           the data behind the "How it works" page
    POST /api/random                {}                           -> profile + hidden truth of a
                                                                    synthetic respondent
    POST /api/next                  {"answers", "asked"}          -> {"next": statement id or null,
                                                                    "total": expected length}: the
                                                                    adaptive quiz's next statement
    POST /api/simulation            {"n", "seed", "archetypes", "cohesion", "polarisation", "bias",
                                     "profile"?}              -> simulated citizens' and the
                                                                    parliament's votes on every bill,
                                                                    bridging clusters, your cluster
    POST /api/vote                  {"profile", "bill", "choice"} -> profile, after recording your
                                                                    vote ("YES"/"NO"/"ABSTAIN", or
                                                                    null to withdraw it) and learning

Start it with `python server.py`: it builds the web app if needed (Node.js and
npm, first run only) and opens it in the browser. Options: `--port`, `--host`,
`--no-browser`. It listens on 127.0.0.1 only unless a host is given; to share
it, put it behind a private network (see deploy/README.md) rather than opening
a port to the internet.

Hardening, since friends may reach it over a network: request bodies are capped
at MAX_BODY, slow clients time out, concurrent requests are capped, nothing a
user sends is logged or stored, unexpected errors return a bare 500, and every
response carries restrictive security headers (CSP, no framing, no sniffing).
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
import random
import shutil
import subprocess
import sys
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import avatar as avatar_module
import scoring
from avatar import (CONFIDENCE_HIGH, CONFIDENCE_LOW, SALIENCE_BUDGET, DELEGATION_LABELS, DELEGATION_MODES, STANCE_LABELS,
                    PoliticalProfile, party_avatar, party_half_ranges, party_range, score_answers)
from axes import AXES, SUB_AXIS_KEYS
from bills import COUNTRIES, DEFAULT_COUNTRY, EXAMPLE_BILLS, bills_for, load_baseline
from ideologies import FAMILY_COLORS, FAMILIES, IDEOLOGIES, find_ideology, popular
from laws import CATEGORIES, LAW_GROUP_BY_KEY, LAW_GROUPS
from questions import LIKERT, QUESTIONS
from questions_extended import EXTENDED_QUESTIONS
from questions_local import local_text
from adaptive import ADAPTIVE_LENGTH, next_question
import simulation
from budget import cost_level
from simulate import ideology_respondent
from i18n import LANGUAGES, translator

WEB_DIST = Path(__file__).resolve().parent / "web" / "dist"
QUESTION_SETS = {"core": QUESTIONS, "extended": EXTENDED_QUESTIONS}
BASELINES = {c: load_baseline(c) for c in COUNTRIES}
PARTY_RANGES = {c: {p.abbreviation: party_range(p, b) for p in b.parties} for c, b in BASELINES.items()}
PARTY_AVATARS = {c: {p.abbreviation: party_avatar(p, b) for p in b.parties} for c, b in BASELINES.items()}


def regressiveness(group, option) -> float:
    """
    Weighted mean of an option's position over its group's sub-axes. Every
    sub-axis has its progressive pole (Equality, Liberty, Progress, Globe,
    Sustainability side) at -1, so higher = more regressive. Used to order options
    in the interface from most regressive to most progressive.
    """
    return track_position(group, option.position)


def track_position(group, scores: dict[str, float]) -> float:
    """Where a point (an option, or the user's sliders) sits on a topic's track, in [-1, 1]."""
    weights = {k: group.weight(k) for k in group.sub_axes}
    return sum(w * scores[k] for k, w in weights.items()) / sum(weights.values())


def main_slider(group) -> str:
    """The sub-axis a topic mainly depends on (its heaviest; the first one on ties)."""
    return max(group.sub_axes, key=group.weight)


def track_poles(group, t) -> list[dict]:
    """
    One track per slider the topic depends on, main slider first: the slider,
    its poles, its broad axis (for colours) and its weight in the topic.
    """
    tracks = []
    for key in sorted(group.sub_axes, key=lambda k: -group.weight(k)):
        axis = next(a for a in AXES if any(s.key == key for s in a.sub_axes))
        sub = next(s for s in axis.sub_axes if s.key == key)
        tracks.append({"slider": key, "negative": t(sub.negative), "positive": t(sub.positive),
                       "axis": axis.key, "weight": group.weight(key)})
    return tracks


def paper_status(baseline, group_key: str) -> list[tuple[str, float]]:
    """The law on paper (ignoring enforcement): its option, shared with the next one if part of the way."""
    if group_key in baseline.progress:
        towards, share = baseline.progress[group_key]
        return [(baseline.laws[group_key], 1 - share), (towards, share)]
    return [(baseline.laws[group_key], 1.0)]


def meta(lang: str = "en", country: str = DEFAULT_COUNTRY) -> dict:
    t = translator(lang)
    baseline = BASELINES[country]
    return {
        "language": lang if lang in LANGUAGES else "en",
        "languages": LANGUAGES,
        "country": t(baseline.country),
        "countryKey": country,
        "countries": {c: t(b.country) for c, b in BASELINES.items()},
        "axes": [{"key": a.key, "name": t(a.name), "negative": t(a.negative), "positive": t(a.positive),
                  "tiers": [t(x) for x in a.tiers],  # labels from the negative extreme to the positive one
                  "subAxes": [{"key": s.key, "name": t(s.name), "negative": t(s.negative),
                               "positive": t(s.positive)} for s in a.sub_axes]} for a in AXES],
        "families": [t(f) for f in FAMILIES if any(i.family == f for i in popular())],
        "familyColors": {t(f): FAMILY_COLORS[f] for f in FAMILIES},
        # "key" is the English name the API expects back; "name" is for display.
        "ideologies": [{"key": i.name, "name": t(i.name), "family": t(i.family)} for i in popular()],
        "likert": [{"label": t(label), "value": value} for label, value in LIKERT.values()],
        "questionSets": {k: len(v) for k, v in QUESTION_SETS.items()},
        "adaptiveLength": ADAPTIVE_LENGTH,
        "salienceBudget": SALIENCE_BUDGET,
        "stanceLabels": {str(k): t(v) for k, v in STANCE_LABELS.items()},
        "delegationModes": [{"key": m, "label": t(DELEGATION_LABELS[m])} for m in DELEGATION_MODES],
        "categories": [t(c) for c in CATEGORIES],
        "lawGroups": [{
            "key": g.key, "name": t(g.name), "category": t(g.category), "modern": g.modern,
            # Options are stops along each slider's track, from its first pole (-1) to the other (+1).
            "tracks": track_poles(g, t),
            "options": [{"key": o.key, "name": t(o.name), "description": t(o.description),
                         "modern": o.modern, "inferable": o.inferable,
                         "position": o.position}
                        for o in sorted(g.options, key=lambda o: (o.position[main_slider(g)], regressiveness(g, o)))],
        } for g in LAW_GROUPS],
    }


def methodology(lang: str = "en", country: str = DEFAULT_COUNTRY) -> dict:
    """Everything behind the results, for the "How it works" page."""
    t = translator(lang)
    baseline = BASELINES[country]

    def positions(laws: dict[str, str]) -> dict[str, str]:
        return {t(LAW_GROUP_BY_KEY[g].name): t(LAW_GROUP_BY_KEY[g].option(o).name) for g, o in laws.items()}

    return {
        "country": t(baseline.country),
        "questionSets": {k: len(v) for k, v in QUESTION_SETS.items()},
        "scoring": {"slope": scoring.SLOPE, "minLevelsForModel": scoring.MIN_LEVELS_FOR_MODEL},
        "matching": {"strengthShare": avatar_module.STRENGTH_SHARE,
                     "convictionFloor": avatar_module.CONVICTION_FLOOR,
                     "abstainThreshold": avatar_module.ABSTAIN_THRESHOLD},
        "learning": {"driftStep": avatar_module.DRIFT_STEP, "flipMargin": avatar_module.FLIP_MARGIN},
        "ideologies": [{"name": t(i.name), "family": t(i.family), "aliases": [t(a) for a in i.aliases],
                        "broad": PoliticalProfile(scores=i.scores()).broad_scores(),
                        "laws": positions(i.laws)}
                       for i in popular()],
        "parties": [{"abbreviation": p.abbreviation, "name": p.name, "position": t(p.position),
                     "ideologies": [t(i) for i in p.ideologies], "seats": p.seats, "votes": p.votes,
                     "confidence": p.confidence, "cohesion": p.cohesion, "source": t(p.source),
                     "broad": party_avatar(p).broad_scores(), "unknown": list(p.unknown),
                     "laws": positions(p.laws)}
                    for p in baseline.parties],
        "currentLaws": positions(baseline.laws),
    }


def questions(question_set: str, lang: str = "en", country: str = DEFAULT_COUNTRY) -> list[dict]:
    t = translator(lang)
    name = BASELINES[country].country
    return [{"id": i, "text": t(local_text(q.text, name))} for i, q in enumerate(QUESTION_SETS[question_set])]


def results(profile: PoliticalProfile, lang: str = "en", country: str = DEFAULT_COUNTRY) -> dict:
    t = translator(lang)
    baseline = BASELINES[country]
    broad = profile.broad_scores()
    x, y = profile.compass_position()
    return {
        "profile": json.loads(profile.to_json()),
        "ideologyName": t(profile.ideology) if profile.ideology else None,
        "compass": {
            "you": {"x": x, "y": y, "development": broad["development"]},
            "parties": [{"abbreviation": p.abbreviation, "seats": p.seats, "cohesion": p.cohesion,
                         "range": PARTY_RANGES[country][p.abbreviation], "rangeEstimated": p.dissent is None,
                         "development": party_avatar(p).broad_scores()["development"], "color": p.color,
                         "broad": party_avatar(p).broad_scores(), "scores": p.scores,
                         "half": party_half_ranges(p, baseline),
                         **dict(zip(("x", "y"), party_avatar(p).compass_position()))}
                        for p in baseline.parties],  # unseated too: shown when picked in the selector
        },
        "axes": [{
            "key": a.key, "score": broad[a.key], "label": t(a.tier(broad[a.key])),
            "subAxes": [{"key": s.key, "score": profile.scores[s.key]} for s in a.sub_axes],
            # Practical examples: topics where this axis decides your preferred law.
            "examples": [{"group": g.key, "topic": t(g.name), "prefer": t(p.name), "over": t(o.name), "stated": stated}
                         for g, p, o, stated in profile.value_examples(a.key)],
        } for a in AXES],
        "ideologies": [{"name": t(i.name), "family": t(i.family), "match": m}
                       for i, m in profile.closest_ideologies(len(popular()), popular())],
        "parties": [{
            "abbreviation": m.party.abbreviation, "name": m.party.name, "seats": m.party.seats, "color": m.party.color,
            "ideologies": [t(i) for i in m.party.ideologies], "estimated": m.party.confidence == "low",
            # Shown in [-1, 1]: 1 = same direction and strength, 0 = unrelated, -1 = opposite.
            "total": 2 * m.total - 1, "values": 2 * m.values - 1, "laws": 2 * m.laws - 1,
            "redLines": [t(LAW_GROUP_BY_KEY[g].name) for g in m.red_lines],
        } for m in profile.party_matches(baseline)],
        "laws": [{
            "group": pos.group.key, "preferred": pos.option.key,
            "current": baseline.laws[pos.group.key], "stated": pos.stated,
            # Part of the way to another option on paper, and how fully it's applied in practice.
            "progress": ({"towards": baseline.progress[pos.group.key][0], "share": baseline.progress[pos.group.key][1]}
                         if pos.group.key in baseline.progress else None),
            "enforcement": ({"level": e.level, "fallback": e.fallback, "note": t(e.note), "source": e.source}
                            if (e := baseline.enforcement.get(pos.group.key)) else None),
            # Positions on the topic's track: your sliders, the law on paper, and the law in practice.
            "track": {
                k: {"paper": round(sum(w * pos.group.option(o).position[k] for o, w in paper_status(baseline, pos.group.key)), 3),
                    "practice": round(sum(w * pos.group.option(o).position[k] for o, w in baseline.status_quo(pos.group.key)), 3)}
                for k in pos.group.sub_axes
            },
            "salience": profile.salience_of(pos.group),
            "delegation": profile.delegation_of(pos.group),
            "confidence": confidence_level(profile.confidence(pos.group)),
            "dealbreaker": pos.group.key in profile.dealbreakers,
            "suggestedDelegation": profile.suggested_delegation(pos.group),
            "stances": [{"option": o.key, "value": v, "source": s,
                         "inferred": round(profile.inferred_stance(pos.group, o), 2)} for o, v, s in pos.stances],
            "scores": {k: round(profile.scores[k], 2) for k in pos.group.sub_axes},
        } for pos in profile.law_positions()],
        "votes": [{
            "key": v.bill.title, "title": t(v.bill.title), "choice": v.choice, "score": v.score, "mode": v.mode,
            "details": bill_details(v.bill, t),
            "cost": {"gdp": v.cost, "level": cost_level(v.cost), "effect": v.cost_effect},
            # How each party in parliament would vote if it voted with its own avatar.
            "partyVotes": [{"abbreviation": p.abbreviation, "seats": p.seats, "color": p.color,
                            "choice": PARTY_AVATARS[country][p.abbreviation].vote_on(v.bill, baseline).choice}
                           for p in baseline.parties if p.seats],
            "you": vote_entry(profile.recorded_vote(v.bill, baseline), t),
            "redLines": [t(LAW_GROUP_BY_KEY[g].name) for g in v.red_lines],
            "moves": [{"group": t(LAW_GROUP_BY_KEY[e.move.group].name), "strength": e.move.strength,
                       "from": t(e.current.name), "fromStance": e.current_stance,
                       "to": t(e.target.name), "toStance": e.target_stance} for e in v.moves],
        } for v in (profile.vote_on(b, baseline) for b in bills_for(baseline))],
        "answered": sum(1 for a in profile.answers if a is not None),
        "opinions": sum(1 for a in profile.answers if a),
    }


@lru_cache(maxsize=32)
def _simulation(country: str, n: int, seed: int, settings: simulation.Settings) -> dict:
    return simulation.simulate(BASELINES[country], n, seed, settings)


def simulation_settings(body: dict) -> simulation.Settings:
    """Settings from a request, clamped to sensible ranges."""
    clamp = lambda x, lo, hi: max(lo, min(hi, float(x)))
    bias = body.get("bias") or {}
    if not isinstance(bias, dict) or not set(bias) <= {a.key for a in AXES}:
        raise ValueError("bias must map broad axes to shifts")
    return simulation.Settings(
        archetypes=int(clamp(body.get("archetypes", 6), 2, 12)),
        cohesion=clamp(body.get("cohesion", 0.6), 0, 1),
        polarisation=clamp(body.get("polarisation", 0.0), 0, 1),
        bias=tuple(sorted((k, round(clamp(v, -0.6, 0.6), 2)) for k, v in bias.items() if v)))


def simulation_view(country: str, n: int, seed: int, settings: simulation.Settings,
                    profile: PoliticalProfile | None, lang: str) -> dict:
    t = translator(lang)
    result = _simulation(country, n, seed, settings)
    return {
        "n": result["n"], "seed": result["seed"], "axisKeys": SUB_AXIS_KEYS,
        "avatars": result["avatars"], "clusters": result["clusters"], "separation": result["separation"],
        "partyCounts": result["partyCounts"],
        "parties": [{"abbreviation": p.abbreviation, "color": p.color, "seats": p.seats,
                     "v": [round(p.scores[k], 2) for k in SUB_AXIS_KEYS],
                     # Members spread this far either side, moving together within a broad axis.
                     "half": [party_half_ranges(p, BASELINES[country])[k] for k in SUB_AXIS_KEYS]}
                    for p in BASELINES[country].parties if p.seats],
        "partyColors": {p.abbreviation: p.color for p in BASELINES[country].parties if p.color},
        "you": simulation.locate(result, profile) if profile else None,
        "bills": [{
            "key": b["bill"].title, "title": t(b["bill"].title),
            **{k: b[k] for k in ("citizens", "citizensPass", "parliament", "parliamentPass",
                                 "byParty", "byCluster", "bridging")},
        } for b in result["bills"]],
    }


def bill_details(bill, t) -> dict | None:
    if not bill.details:
        return None
    d = bill.details
    return {"reference": t(d["reference"]), "summary": t(d["summary"]), "changes": t(d["changes"]),
            "pros": [t(x) for x in d["pros"]], "cons": [t(x) for x in d["cons"]],
            "examples": [t(x) for x in d["examples"]], "realVote": d.get("real_vote"), "sources": d.get("sources", [])}


def confidence_level(value: float) -> dict:
    level = "high" if value >= CONFIDENCE_HIGH else "low" if value < CONFIDENCE_LOW else "medium"
    return {"value": round(value, 2), "level": level}


def vote_entry(entry: dict | None, t) -> dict | None:
    """The user's recorded vote on a bill, with what the avatar learned from it."""
    if entry is None:
        return None
    return {
        "choice": entry["you"], "avatar": entry["avatar"], "date": entry["date"],
        "learnedTopics": [t(LAW_GROUP_BY_KEY[g].name) for g in entry["stance_deltas"]],
        "sliders": {k: round(v, 3) for k, v in entry["slider_deltas"].items()},
    }


BILL_BY_TITLE = {b.title: b for b in EXAMPLE_BILLS}


def random_person(lang: str = "en") -> dict:
    """A synthetic person (random ideology + variation) answers the extended quiz."""
    t = translator(lang)
    rng = random.Random()
    person = ideology_respondent(rng)
    profile = score_answers(person.answer_all(EXTENDED_QUESTIONS, rng), EXTENDED_QUESTIONS, "extended")
    truth = PoliticalProfile(scores=person.position).broad_scores()
    errors = [abs(profile.scores[k] - v) for k, v in person.position.items()]
    return {
        "profile": json.loads(profile.to_json()),
        "respondent": {
            "ideology": t(person.ideology.name),
            "acquiescence": person.acquiescence,
            "axes": [{"key": k, "true": truth[k], "estimated": v}
                     for k, v in profile.broad_scores().items()],
            "meanError": sum(errors) / len(errors),
        },
    }


def profile_from(data: dict) -> PoliticalProfile:
    return PoliticalProfile.from_json(json.dumps(data))


# Largest request body accepted. A full extended-quiz profile with every
# position rated is well under 100 kB.
MAX_BODY = 256 * 1024
# Seconds a client may take to send its request before it is dropped.
REQUEST_TIMEOUT = 10
# Requests handled at once; more are refused instead of spawning threads.
MAX_CONCURRENT = 32

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class Handler(SimpleHTTPRequestHandler):
    timeout = REQUEST_TIMEOUT
    server_version = "PoliticalAvatar"  # don't advertise the Python version
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIST), **kwargs)

    def end_headers(self):
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def list_directory(self, path):  # never list folders
        self.send_error(HTTPStatus.NOT_FOUND)
        return None

    def log_message(self, format, *args):  # keep the terminal quiet
        pass

    def send_json(self, data, status=HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def country(self) -> str:
        country = parse_qs(urlparse(self.path).query).get("country", [DEFAULT_COUNTRY])[0]
        return country if country in BASELINES else DEFAULT_COUNTRY

    def language(self) -> str:
        return parse_qs(urlparse(self.path).query).get("lang", ["en"])[0]

    def do_GET(self):
        url = urlparse(self.path)
        lang = self.language()
        if url.path == "/api/meta":
            return self.send_json(meta(lang, self.country()))
        if url.path == "/api/methodology":
            return self.send_json(methodology(lang, self.country()))
        if url.path == "/api/questions":
            question_set = parse_qs(url.query).get("set", ["core"])[0]
            if question_set not in QUESTION_SETS:
                return self.send_json({"error": "unknown question set"}, HTTPStatus.BAD_REQUEST)
            return self.send_json(questions(question_set, lang, self.country()))
        if url.path.startswith("/api/"):
            return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        # Single-page app: unknown paths serve index.html.
        if not (WEB_DIST / url.path.lstrip("/")).is_file():
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self.send_json({"error": "bad Content-Length"}, HTTPStatus.BAD_REQUEST)
        if not 0 <= length <= MAX_BODY:
            self.close_connection = True
            return self.send_json({"error": "request too large"}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("expected a JSON object")
            path = urlparse(self.path).path
            if path == "/api/score":
                question_set = body.get("set", "core")
                questions = EXTENDED_QUESTIONS if question_set == "adaptive" else QUESTION_SETS[question_set]
                profile = score_answers(body["answers"], questions, question_set)
                return self.send_json(json.loads(profile.to_json()))
            if path == "/api/ideology":
                profile = PoliticalProfile.from_ideology(find_ideology(body["name"]))
                return self.send_json(json.loads(profile.to_json()))
            if path == "/api/random":
                return self.send_json(random_person(self.language()))
            if path == "/api/simulation":
                profile = profile_from(body["profile"]) if body.get("profile") else None
                return self.send_json(simulation_view(
                    self.country(), int(body.get("n", 500)), int(body.get("seed", 1)),
                    simulation_settings(body), profile, self.language()))
            if path == "/api/next":
                answers = body["answers"]
                if len(answers) != len(EXTENDED_QUESTIONS):
                    raise ValueError("answers must cover the extended quiz")
                asked = {int(i) for i in body.get("asked", [])}
                return self.send_json({"next": next_question(answers, asked),
                                       "total": ADAPTIVE_LENGTH})
            if path == "/api/vote":
                profile = profile_from(body["profile"])
                baseline = BASELINES[self.country()]
                bill = BILL_BY_TITLE[body["bill"]]
                if bill not in bills_for(baseline):
                    raise ValueError("bill does not apply to this country")
                profile.record_vote(bill, baseline, body.get("choice"))
                return self.send_json(json.loads(profile.to_json()))
            if path == "/api/results":
                return self.send_json(results(profile_from(body["profile"]), self.language(), self.country()))
            return self.send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except (KeyError, ValueError, TypeError, AttributeError) as e:
            return self.send_json({"error": str(e)[:200]}, HTTPStatus.BAD_REQUEST)
        except Exception:  # never show internals to a remote client
            return self.send_json({"error": "internal error"}, HTTPStatus.INTERNAL_SERVER_ERROR)


class Server(ThreadingHTTPServer):
    """ThreadingHTTPServer that refuses requests beyond MAX_CONCURRENT."""
    daemon_threads = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.slots = threading.BoundedSemaphore(MAX_CONCURRENT)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


def serve(port: int = 0, host: str = "127.0.0.1") -> Server:
    """Create a server (default localhost only; port 0 = any free port); call serve_forever() on it."""
    return Server((host, port), Handler)


WEB = Path(__file__).resolve().parent / "web"


def build_web() -> None:
    """(Re)build web/dist when it's missing or older than the sources; needs Node.js + npm."""
    dist = WEB_DIST / "index.html"
    sources = [p for p in (WEB / "src").rglob("*") if p.is_file()] if (WEB / "src").exists() else []
    if dist.exists() and (not sources or dist.stat().st_mtime >= max(p.stat().st_mtime for p in sources)):
        return
    if not shutil.which("npm"):
        sys.exit("The interface needs Node.js and npm to build it once: https://nodejs.org")
    if not (WEB / "node_modules").exists():
        print("Installing the interface's dependencies (first run only)...")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=WEB, check=True)
    print("Building the interface...")
    subprocess.run(["npm", "run", "build"], cwd=WEB, check=True, stdout=subprocess.DEVNULL)


def main() -> None:
    parser = argparse.ArgumentParser(description="Political Avatar: web app and API")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1",
                        help="address to listen on (default: this computer only)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser")
    args = parser.parse_args()
    build_web()
    server = serve(args.port, args.host)
    url = f"http://{args.host}:{server.server_port}"
    print(f"Political Avatar is running at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        import webbrowser
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
