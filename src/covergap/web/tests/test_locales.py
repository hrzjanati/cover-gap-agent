"""Every language has every text, and every text is used."""

import json
import re

import pytest

from covergap.analysis.models.schemas import Cover, CoverStatus, Level
from covergap.cases.models.risk import AREAS, caution
from covergap.web.views.pages import STATIC

CATALOGS = {p.stem: json.loads(p.read_text()) for p in (STATIC / "locale").glob("*.json")}
ENGLISH = CATALOGS["en"]
CODE = "\n".join(p.read_text() for p in STATIC.rglob("*.js"))
PYTHON = "\n".join(p.read_text() for p in STATIC.parents[2].rglob("*.py"))


ERRORS = set(re.findall(r'(?:Error|error)\(\s*"([a-z_]+)"', PYTHON)) | {"request_failed"}
MADE_KEYS = {  # keys that the page puts together from a value
    "cover": set(Cover),
    "status": set(CoverStatus),
    "level": set(Level),
    "caution": {caution(i).replace(" ", "_") for i in (None, 0, 30, 60)},
    "risk": set(AREAS),
    "finding": {"risk", "control", "policy"},
    "progress": {"opening", *re.findall(r'(?:enter\(|stage.*? = )"(\w+)"', PYTHON)},
    "standard": {"hswa", "mhswr", "hse", "riddor", "iso", "ilo"},
    "error": ERRORS,
}


def forms(text) -> list[str]:
    return list(text.values()) if isinstance(text, dict) else [text]


def test_the_page_offers_exactly_the_catalogs_we_have():
    listed = re.search(r"LANGUAGES = \{(.+?)\}", CODE)[1]
    assert (
        set(re.findall(r"'?([\w-]+)'?: '", listed)) == set(CATALOGS) == {"en", "es", "fr", "de-AT"}
    )


@pytest.mark.parametrize("code", CATALOGS)
def test_catalog_is_complete(code):
    catalog = CATALOGS[code]
    assert catalog.keys() == ENGLISH.keys()
    for key, text in catalog.items():
        assert isinstance(text, dict) == isinstance(ENGLISH[key], dict), key
        wanted = set(re.findall(r"\{(\w+)\}", forms(ENGLISH[key])[-1]))
        for form in forms(text):
            assert form.strip(), key
            assert set(re.findall(r"\{(\w+)\}", form)) == wanted, key


def test_every_key_in_the_code_exists_and_every_key_is_used():
    fixed = set(re.findall(r"'([a-z]+\.\w+)'", CODE)) - {"app.js"}
    made = {f"{group}.{code}" for group, codes in MADE_KEYS.items() for code in codes}
    assert set(re.findall(r"`([a-z]+)\.\$\{", CODE)) == set(MADE_KEYS)
    assert fixed | made == ENGLISH.keys()
