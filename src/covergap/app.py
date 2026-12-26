"""Puts the parts together and starts the server. Single user, bound to localhost by default."""

import os
from collections.abc import Callable
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from covergap.analysis.infrastructure.llm import default_llm
from covergap.analysis.infrastructure.pdf import read_pdf
from covergap.analysis.infrastructure.stub import StubLLM
from covergap.analysis.services.ports import LLM
from covergap.cases.controllers.cases import Examples, case_routes, handle_errors
from covergap.cases.infrastructure.store import Store
from covergap.cases.models.case import Case
from covergap.cases.services.cases import CaseService
from covergap.cases.services.ports import CaseStore
from covergap.web.controllers.pages import add_pages
from covergap.web.controllers.same_origin import block_other_sites

SAMPLE = Path(__file__).parents[2] / "evals" / "cases" / "fennbridge"
REAL_RUN = Path(__file__).parent / "cases" / "samples" / "cranswick-2026.json"
EXAMPLES = Examples(
    company="Fennbridge Foods Ltd (fictional)",
    files=lambda: [(p.name, p.read_bytes()) for p in sorted(SAMPLE.glob("*.pdf"))],
    make_llm=StubLLM,
    saved_run=lambda: Case.model_validate_json(REAL_RUN.read_text()),
)


def create_app(
    store: CaseStore | None = None, llm_factory: Callable[[], LLM] = default_llm
) -> FastAPI:
    app = FastAPI(title="Cover gap agent")
    hosts = os.getenv("COVERGAP_HOSTS", "localhost,127.0.0.1,testserver").split(",")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    block_other_sites(app)
    handle_errors(app)
    service = CaseService(store or Store(), read_pdf)
    app.include_router(case_routes(service, llm_factory, EXAMPLES))
    add_pages(app)
    return app


def main() -> None:
    load_dotenv()
    uvicorn.run(create_app(), host="127.0.0.1", port=int(os.getenv("PORT", "8400")))
