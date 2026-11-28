"""
Anchor each CHES party's Economic axis to CHES's overall economic left-right.

Usage:
    python scripts/anchor_ches.py [ches.csv]    # updates baselines/*.json in place

The four Economic sliders come from separate CHES questions (deregulation,
spendvtax, redistribution, lrecon), and their mean can drift from where
experts place the party overall: Portugal's PS averaged -0.43 while CHES's
lrecon puts it at -0.16. This shifts the four sliders by the same amount so
their mean (the party's Economic axis and compass x) equals (lrecon - 5) / 5,
keeping the differences between sliders. Sliders are clamped to [-1, 1], and
the shift is repeated until the mean lands within 0.005 of the target.

Parties are matched to CHES rows by their four internal-dissent ratings,
which were copied from CHES by import_ches.py and are unique per party.
Hand-estimated parties (no dissent data) are left alone. Downloads the CHES
2024 CSV unless a local copy is given.
"""

from __future__ import annotations

import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_ches import CHES_URL, DISSENT  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COUNTRIES = ["portugal", "spain", "germany", "france", "italy", "czechia"]
ECONOMIC = ["regulation", "fiscal", "welfare", "ownership"]
DISSENT_KEYS = ("economy", "social", "eu", "immigration")
NOTE = "; Economic sliders shifted so their mean matches CHES lrecon (scripts/anchor_ches.py)"


def load_rows(path: str | None) -> list[dict[str, str]]:
    if path:
        return list(csv.DictReader(open(path, encoding="utf-8")))
    with urllib.request.urlopen(CHES_URL) as response:
        return list(csv.DictReader(io.StringIO(response.read().decode("utf-8"))))


def match(party: dict, rows: list[dict[str, str]]) -> dict[str, str]:
    def distance(row: dict[str, str]) -> float:
        return sum(abs(float(row[v] or 99) - party["dissent"][k]) for v, k in zip(DISSENT, DISSENT_KEYS))
    best = min(rows, key=distance)
    if distance(best) > 0.05:
        raise SystemExit(f"No CHES row matches {party['abbreviation']}")
    return best


def anchor(scores: dict[str, float], target: float) -> None:
    for _ in range(10):
        mean = sum(scores[k] for k in ECONOMIC) / len(ECONOMIC)
        if abs(mean - target) < 0.005:
            return
        for k in ECONOMIC:
            scores[k] = round(max(-1.0, min(1.0, scores[k] + target - mean)), 2)


def main() -> None:
    rows = load_rows(sys.argv[1] if len(sys.argv) > 1 else None)
    for country in COUNTRIES:
        path = ROOT / "baselines" / f"{country}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for party in data["parties"]:
            if not party.get("dissent"):
                continue
            row = match(party, rows)
            target = (float(row["lrecon"]) - 5) / 5
            before = sum(party["scores"][k] for k in ECONOMIC) / len(ECONOMIC)
            anchor(party["scores"], target)
            if NOTE not in party["source"]:
                party["source"] += NOTE
            print(f"{country:9} {party['abbreviation']:10} {before:+.2f} -> {target:+.2f}")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
