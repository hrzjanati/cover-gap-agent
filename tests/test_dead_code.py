"""RULES.md, rule 6: no dead code and no duplicate code. Vulture covers Python functions and names."""

import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parents[1]
STATIC = ROOT / "src" / "covergap" / "web" / "views" / "static"
SCRIPTS = [*STATIC.rglob("*.js"), ROOT / "demo" / "demo.js"]
SAME_LINES = 6


def test_no_dead_python():
    done = subprocess.run(["vulture"], cwd=ROOT, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_script_and_export_is_used():
    used = defaultdict(set)
    for path in SCRIPTS:
        for names, target in re.findall(r"import \{([^}]+)\} from '([^']+)'", path.read_text()):
            base = STATIC.parent if path.name == "demo.js" else path.parent
            file = (base / target).resolve()
            assert file.exists(), f"{path.name} imports {target}"
            used[file] |= {n.strip() for n in names.split(",")}
    starts = {STATIC / "app.js", STATIC / "theme.js", ROOT / "demo" / "demo.js"}
    for path in set(SCRIPTS) - starts:
        exported = set(
            re.findall(
                r"^export (?:async )?(?:const|function) (\w+)", path.read_text(), re.MULTILINE
            )
        )
        assert exported <= used[path] | for_tests(path), f"{path.name}: {exported - used[path]}"


def for_tests(path: Path) -> set[str]:
    """The seam that lets tests set a catalog without a server."""
    return {"setCatalog"} if path.name == "i18n.js" else set()


def test_every_import_is_used():
    for path in SCRIPTS:
        text = path.read_text()
        for names in re.findall(r"import \{([^}]+)\} from", text):
            for name in names.split(","):
                assert len(re.findall(rf"\b{name.strip()}\b", text)) > 1, f"{path.name}: {name}"


def test_every_style_is_used():
    styles = re.sub(
        r"/\*.*?\*/|\{[^{}]*\}", " ", (STATIC / "styles.css").read_text(), flags=re.DOTALL
    )
    code = "\n".join(p.read_text() for p in [*SCRIPTS, *STATIC.parent.glob("templates/*.html")])
    selectors = re.sub(r"@media[^{]*", " ", styles)
    scores = {f"c{a * b}" for a in (1, 2, 3) for b in (1, 2, 3)}  # made from severity x likelihood
    statuses = {"evidenced", "unclear", "not_evidenced"}
    for name in set(re.findall(r"[.#]([a-z][\w-]*)", selectors)) - scores - statuses:
        assert re.search(rf"['\"`\s]{re.escape(name)}['\"`\s]", code), f"unused style: {name}"


def test_no_copied_blocks():
    seen = {}
    files = [*SCRIPTS, *(p for f in ("src", "demo", "evals") for p in (ROOT / f).rglob("*.py"))]
    for path in files:
        if "tests" in path.parts:
            continue
        lines = [(n, x.strip()) for n, x in enumerate(path.read_text().splitlines(), 1)]
        lines = [(n, x) for n, x in lines if len(x) > 3 and not x.startswith(("import", "from"))]
        for start in range(len(lines) - SAME_LINES + 1):
            block = lines[start : start + SAME_LINES]
            key = tuple(x for _, x in block)
            where = seen.setdefault(key, (path, block[0][0]))
            if where != (path, block[0][0]):
                raise AssertionError(
                    f"{path.name}:{block[0][0]} repeats {where[0].name}:{where[1]}"
                )
