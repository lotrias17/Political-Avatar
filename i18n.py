"""
Translations of the engine's content (statements, sliders, topics, options,
ideologies, ...) for the web interface.

Content translations live in locales/<language>.json as a flat mapping from
the English source text to its translation (the "source text as key"
convention of gettext). English needs no file. Missing entries fall back to
English, and `python -m i18n` / tests/test_i18n.py list them.

The web app's own text (buttons, headings) is translated in web/src/locales/.
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

LOCALES = Path(__file__).resolve().parent / "locales"
LANGUAGES = {"en": "English", "pt-PT": "Português", "es-PE": "Español"}


@lru_cache(maxsize=None)
def catalogue(language: str) -> dict[str, str]:
    path = LOCALES / f"{language}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def translator(language: str):
    """A function translating English content into `language` (English if unknown)."""
    table = catalogue(language) if language in LANGUAGES else {}
    return lambda text: table.get(text, text) if text else text


def source_strings() -> set[str]:
    """Every English content string the API can send."""
    from avatar import DELEGATION_LABELS, STANCE_LABELS
    from axes import AXES
    from bills import COUNTRIES, EXAMPLE_BILLS, load_baseline
    from ideologies import FAMILIES, IDEOLOGIES
    from laws import CATEGORIES, LAW_GROUPS
    from questions import LIKERT
    from questions_extended import EXTENDED_QUESTIONS

    strings: set[str] = set()
    strings |= {q.text for q in EXTENDED_QUESTIONS}
    from questions_local import LOCAL_STATEMENTS
    strings |= {text for versions in LOCAL_STATEMENTS.values() for text in versions.values()}
    for axis in AXES:
        strings |= {axis.name, axis.negative, axis.positive, *axis.tiers}
        for s in axis.sub_axes:
            strings |= {s.name, s.negative, s.positive}
    strings |= set(FAMILIES) | set(CATEGORIES)
    strings |= {name for i in IDEOLOGIES for name in (i.name, *i.aliases)}
    for g in LAW_GROUPS:
        strings.add(g.name)
        for o in g.options:
            strings |= {o.name, o.description}
    strings |= {label for label, _ in LIKERT.values()}
    strings |= set(STANCE_LABELS.values()) | set(DELEGATION_LABELS.values())
    strings |= {b.title for b in EXAMPLE_BILLS}
    for b in EXAMPLE_BILLS:
        if b.details:
            d = b.details
            strings |= {d["reference"], d["summary"], d["changes"], *d["pros"], *d["cons"], *d["examples"]}
    for country in COUNTRIES:
        baseline = load_baseline(country)
        strings.add(baseline.country)
        for p in baseline.parties:
            strings |= {p.position, p.source, *p.ideologies}
        strings |= {e.note for e in baseline.enforcement.values()}
    strings.discard("")
    return strings


def missing(language: str) -> list[str]:
    return sorted(source_strings() - catalogue(language).keys())


if __name__ == "__main__":
    for language in LANGUAGES:
        if language != "en":
            gaps = missing(language)
            print(f"{language}: {len(gaps)} missing")
            for text in gaps[: int(sys.argv[1]) if len(sys.argv) > 1 else 10]:
                print("   ", text)
