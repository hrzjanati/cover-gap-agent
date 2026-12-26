"""Builds the static demo for GitHub Pages: uv run python demo/build.py site"""

import sys
from pathlib import Path

from covergap.app import REAL_RUN, SAMPLE, STATIC
from covergap.infrastructure.pdf import read_pdf
from covergap.infrastructure.stub import StubLLM
from covergap.models.case import Case
from covergap.services.analysis import analyse


def build(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    page = (STATIC / "index.html").read_text()
    if page.count("</head>") != 1:
        raise SystemExit("index.html needs exactly one </head>")
    page = page.replace("</head>", '<script src="demo.js"></script>\n</head>')
    (target / "index.html").write_text(page)
    (target / "static").mkdir(exist_ok=True)
    for name in ("styles.css", "app.js"):
        (target / "static" / name).write_text((STATIC / name).read_text())
    (target / "demo.js").write_text(Path(__file__).with_name("demo.js").read_text())

    documents = [
        read_pdf(p.read_bytes(), p.name, f"D{i}")
        for i, p in enumerate(sorted(SAMPLE.glob("*.pdf")), 1)
    ]
    fictional = Case(
        company="Fennbridge Foods Ltd (fictional)",
        documents=documents,
        analysis=analyse(documents, StubLLM()),
    )
    real = Case.model_validate_json(REAL_RUN.read_text())
    (target / "fictional.json").write_text(fictional.model_dump_json())
    (target / "cranswick.json").write_text(real.model_dump_json())


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "site"))
