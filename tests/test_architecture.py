"""Clean architecture, enforced: every import points inwards."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1] / "src" / "covergap"
ALLOWED = {
    "models": {"models"},
    "services": {"models", "services"},
    "views": {"models", "views"},
    "infrastructure": {"models", "services", "infrastructure"},
    "controllers": {"models", "services", "views", "controllers"},
}
OUTSIDE = {"fastapi", "starlette", "uvicorn", "openai", "anthropic", "sqlite3", "pypdf", "dotenv"}


def imports(path: Path) -> set[str]:
    """Layer names for imports inside the project, package names for the rest."""
    found = set()
    here = path.relative_to(ROOT.parent).parts[:-1]
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names = [a.name.split(".") for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = list(here[: len(here) - node.level + 1]) if node.level else []
            base += node.module.split(".") if node.module else []
            names = (
                [base] if len(base) > 1 or not node.level else [[*base, a.name] for a in node.names]
            )
        else:
            continue
        found |= {n[1] if n[0] == "covergap" and len(n) > 1 else n[0] for n in names}
    return found


@pytest.mark.parametrize("layer", ALLOWED)
def test_imports_point_inwards(layer):
    layers = set(ALLOWED) | {"app"}
    for path in (ROOT / layer).rglob("*.py"):
        used = imports(path)
        assert used & layers <= ALLOWED[layer], path
        if layer in ("models", "services", "views"):
            assert not used & OUTSIDE, path
