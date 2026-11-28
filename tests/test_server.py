"""The JSON API behind the graphical interface (server.py)."""

import json
import threading
import urllib.error
import urllib.request

import pytest

import server
from ideologies import popular
from questions import QUESTIONS
from questions_extended import EXTENDED_QUESTIONS


@pytest.fixture(scope="module")
def base():
    srv = server.serve(0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def get(base, path):
    return json.loads(urllib.request.urlopen(base + path).read())


def post(base, path, body):
    request = urllib.request.Request(base + path, json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(request).read())


def test_meta_and_questions(base):
    meta = get(base, "/api/meta")
    assert meta["questionSets"] == {"core": len(QUESTIONS), "extended": len(EXTENDED_QUESTIONS)}
    assert len(get(base, "/api/questions?set=extended")) == len(EXTENDED_QUESTIONS)


def test_quiz_to_results(base):
    profile = post(base, "/api/score", {"set": "core", "answers": [1.0] * len(QUESTIONS)})
    results = post(base, "/api/results", {"profile": profile})
    assert {"compass", "axes", "ideologies", "parties", "laws", "votes"} <= set(results)
    assert results["answered"] == len(QUESTIONS)


def test_law_edits_round_trip(base):
    profile = post(base, "/api/ideology", {"name": "Social democracy"})
    profile["law_stances"]["governance_principles"] = {"monarchy": 2}
    profile["salience"]["welfare"] = 5
    results = post(base, "/api/results", {"profile": profile})
    law = next(l for l in results["laws"] if l["group"] == "governance_principles")
    assert law["preferred"] == "monarchy" and law["stated"]
    assert next(l for l in results["laws"] if l["group"] == "welfare")["salience"] == 5


def test_bad_requests_return_400(base):
    with pytest.raises(urllib.error.HTTPError) as error:
        post(base, "/api/ideology", {"name": "Nonsense"})
    assert error.value.code == 400
    with pytest.raises(urllib.error.HTTPError) as error:
        get(base, "/api/questions?set=huge")
    assert error.value.code == 400


def test_random_person(base):
    data = post(base, "/api/random", {})
    assert data["profile"]["question_set"] == "extended"
    assert len(data["profile"]["answers"]) == len(EXTENDED_QUESTIONS)
    assert data["respondent"]["meanError"] < 0.2
    assert post(base, "/api/results", {"profile": data["profile"]})["answered"] == len(EXTENDED_QUESTIONS)


def test_methodology(base):
    data = get(base, "/api/methodology")
    assert len(data["parties"]) == 24 and len(data["ideologies"]) == len(popular())
    psd = next(p for p in data["parties"] if p["abbreviation"] == "PPD/PSD")
    assert 0 < psd["cohesion"] < 1 and "development" in psd["broad"]


def test_oversized_body_is_refused(base):
    request = urllib.request.Request(base + "/api/results", b"x" * (server.MAX_BODY + 1),
                                     {"Content-Type": "application/json"})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)
    assert error.value.code == 413


def test_non_object_body_returns_400(base):
    request = urllib.request.Request(base + "/api/results", b"[1, 2]", {"Content-Type": "application/json"})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request)
    assert error.value.code == 400


def test_security_headers_and_no_version_banner(base):
    response = urllib.request.urlopen(base + "/api/meta")
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "Python" not in response.headers["Server"]


def test_files_outside_the_app_are_not_served(base):
    for path in ("/../server.py", "/%2e%2e/server.py", "/../../etc/passwd", "/assets/"):
        body = urllib.request.urlopen(base + path).read()
        assert b"import" not in body and b"root:" not in body, path


def test_vote_endpoint_learns_and_withdraws(base):
    profile = post(base, "/api/ideology", {"name": "Social democracy"})
    profile["law_stances"] = {}
    title = "Create a regulated cannabis market"
    vote = next(v for v in post(base, "/api/results", {"profile": profile})["votes"] if v["key"] == title)
    choice = "NO" if vote["choice"] == "YES" else "YES"
    learned = post(base, "/api/vote", {"profile": profile, "bill": title, "choice": choice})
    vote = next(v for v in post(base, "/api/results", {"profile": learned})["votes"] if v["key"] == title)
    assert vote["choice"] == choice and vote["you"]["choice"] == choice
    withdrawn = post(base, "/api/vote", {"profile": learned, "bill": title, "choice": None})
    assert withdrawn["vote_log"] == [] and withdrawn["learned"] == {}


def test_country_parameter(base):
    peru = get(base, "/api/meta?country=peru")
    assert peru["countryKey"] == "peru" and set(peru["countries"]) >= {"portugal", "peru"}
    profile = post(base, "/api/ideology", {"name": "Conservatism"})
    results = post(base, "/api/results?country=peru", {"profile": profile})
    assert {"FP", "RP"} <= {p["abbreviation"] for p in results["parties"]}
    assert all(law["confidence"]["level"] in {"low", "medium", "high"} for law in results["laws"])
    with pytest.raises(urllib.error.HTTPError) as error:
        post(base, "/api/vote?country=peru", {"profile": profile, "bill": "Back deeper EU fiscal and defence integration",
                                              "choice": "YES"})
    assert error.value.code == 400
    assert get(base, "/api/meta?country=atlantis")["countryKey"] == "portugal"


def test_adaptive_quiz_runs_to_the_end(base):
    answers, asked = [None] * len(EXTENDED_QUESTIONS), []
    while True:
        step = post(base, "/api/next", {"answers": answers, "asked": asked})
        if step["next"] is None:
            break
        asked.append(step["next"])
        answers[step["next"]] = 0.5 if len(asked) % 2 else -0.5
    assert len(asked) == step["total"] and len(set(asked)) == len(asked)


def test_simulation(base):
    profile = post(base, "/api/ideology", {"name": "Social democracy"})
    sim = post(base, "/api/simulation", {"n": 60, "seed": 3, "archetypes": 5, "cohesion": 0.8,
                                         "bias": {"economic": 0.2}, "profile": profile})
    assert sim["n"] == len(sim["avatars"]) == 60
    assert sum(c["size"] for c in sim["clusters"]) == 60
    assert 0 <= sim["you"]["cluster"] < len(sim["clusters"])
    for bill in sim["bills"]:
        assert sum(bill["citizens"].values()) == 60
        assert sum(bill["parliament"].values()) == 230
    with pytest.raises(urllib.error.HTTPError) as error:
        post(base, "/api/simulation", {"bias": {"martians": 1}})
    assert error.value.code == 400
