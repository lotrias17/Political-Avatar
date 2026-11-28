"""Content translations (locales/) and the API's ?lang= parameter."""

import pytest

import i18n
import server


@pytest.mark.parametrize("language", [l for l in i18n.LANGUAGES if l != "en"])
def test_every_content_string_is_translated(language):
    assert i18n.missing(language) == []


@pytest.mark.parametrize("language", [l for l in i18n.LANGUAGES if l != "en"])
def test_no_stale_translations(language):
    """Entries whose English source no longer exists should be removed."""
    assert sorted(i18n.catalogue(language).keys() - i18n.source_strings()) == []


def test_api_translates_content():
    meta = server.meta("pt-PT")
    assert meta["axes"][0]["name"] == "Económico"
    # Ideology keys stay English so the API can find them again.
    ideology = next(i for i in meta["ideologies"] if i["key"] == "Social democracy")
    assert ideology["name"] == "Social-Democracia"
    assert server.questions("core", "es-PE")[0]["text"].startswith("Las grandes empresas")


def test_unknown_language_falls_back_to_english():
    assert server.meta("xx")["axes"][0]["name"] == "Economic"


def _keys(tree, prefix=""):
    keys = set()
    for k, v in tree.items():
        keys |= _keys(v, f"{prefix}{k}.") if isinstance(v, dict) else {prefix + k}
    return keys


@pytest.mark.parametrize("language", [l for l in i18n.LANGUAGES if l != "en"])
def test_interface_locales_match_english(language):
    import json
    from pathlib import Path

    folder = Path(__file__).resolve().parent.parent / "web" / "src" / "locales"
    english = _keys(json.loads((folder / "en.json").read_text(encoding="utf-8")))
    other = _keys(json.loads((folder / f"{language}.json").read_text(encoding="utf-8")))
    assert english - other == set(), "missing"
    assert other - english == set(), "stale"


@pytest.mark.parametrize("language", [l for l in i18n.LANGUAGES if l != "en"])
def test_translations_keep_placeholders(language):
    import re

    def fields(text):
        return sorted(re.findall(r"\{[^{}]*\}", text))

    bad = [k for k, v in i18n.catalogue(language).items() if fields(k) != fields(v)]
    assert bad == []

