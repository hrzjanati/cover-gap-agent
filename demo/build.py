"""Builds the static demo for GitHub Pages: uv run python demo/build.py site"""

import shutil
import sys
from pathlib import Path

from covergap.analysis.infrastructure.pdf import read_pdf
from covergap.analysis.services.analysis import analyse, read_documents
from covergap.app import EXAMPLES
from covergap.cases.models.case import Case
from covergap.web.views.pages import STATIC, render_page


def build(target: Path) -> None:
    shutil.copytree(STATIC, target / "static", dirs_exist_ok=True)
    shutil.copy(Path(__file__).with_name("demo.js"), target)
    (target / "index.html").write_text(render_page("index.html", demo=True))

    documents = read_documents(EXAMPLES.files(), read_pdf)
    analysis = analyse(documents, EXAMPLES.make_llm())
    fictional = Case(company=EXAMPLES.company, documents=documents, analysis=analysis)
    (target / "fictional.json").write_text(fictional.model_dump_json())
    (target / "cranswick.json").write_text(EXAMPLES.saved_run().model_dump_json())


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "site"))
