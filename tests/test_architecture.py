"""Clean architecture, enforced: every import points inwards, in every app."""

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "src" / "covergap"
LAYERS = {
    "models": {"models"},
    "services": {"models", "services"},
    "views": {"models", "views"},
    "infrastructure": {"models", "services", "infrastructure"},
    "controllers": {"models", "services", "views", "controllers"},
}
APPS = {"analysis": {"analysis"}, "cases": {"analysis", "cases"}, "web": {"web"}}
PACKAGES = {  # third-party packages that each layer may use
    "models": {"pydantic"},
    "services": {"pydantic", "langgraph"},
    "views": {"jinja2"},
    "infrastructure": {"pydantic", "openai", "anthropic", "pypdf", "sqlite3"},
    "controllers": {"pydantic", "fastapi"},
}
OUTSIDE = {
    "importlib",
    "sqlite3",
    "http",
    "socket",
    "urllib.request",
}  # standard library, but still the outside


def imports(source: str) -> set[str]:
    """Full dotted names. 'from a import b' gives a.b, so a package import cannot hide a layer."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert not node.level, "use absolute imports"
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return found


def problems(source: str, app: str, layer: str) -> list[str]:
    bad = []
    for name in imports(source):
        package, *rest = name.split(".")
        if package == "covergap":
            inside = rest[:1] == ["helpers"] or (
                len(rest) > 1 and rest[0] in APPS[app] and rest[1] in LAYERS[layer]
            )
        elif any(name == o or name.startswith(f"{o}.") for o in OUTSIDE):
            inside = package in PACKAGES[layer]
        else:
            inside = package in PACKAGES[layer] or package in sys.stdlib_module_names
        if not inside:
            bad.append(name)
    return bad


def test_only_known_apps_and_layers_exist():
    folders = {p.name for p in ROOT.iterdir() if p.is_dir() and p.name != "__pycache__"}
    assert folders == {*APPS, "helpers"}
    assert {p.name for p in ROOT.glob("*.py")} == {"__init__.py", "app.py"}
    for app in APPS:
        inside = {p.name for p in (ROOT / app).iterdir() if p.name != "__pycache__"}
        assert inside <= {*LAYERS, "tests", "samples", "__init__.py"}
        assert list((ROOT / app / "tests").glob("test_*.py")), f"{app} has no tests"


@pytest.mark.parametrize("app", APPS)
def test_imports_point_inwards(app):
    for layer in LAYERS:
        for path in (ROOT / app / layer).rglob("*.py"):
            assert not problems(path.read_text(), app, layer), path


def test_helpers_depend_on_nothing_here():
    for path in (ROOT / "helpers").glob("*.py"):
        assert {n.split(".")[0] for n in imports(path.read_text())} <= sys.stdlib_module_names


@pytest.mark.parametrize(
    "source",
    [
        "from covergap import app",
        "from covergap.cases import infrastructure",
        "from covergap.cases.infrastructure import store",
        "from covergap.web.views import pages",
        "import covergap.other",
        "import covergap",
        "import importlib",
        "import httpx",
        "import sqlite3",
    ],
)
def test_the_check_catches_bad_imports(source):
    assert problems(source, "cases", "services")
