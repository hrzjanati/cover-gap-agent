"""Puts the parts together and starts the server. Single user, bound to localhost by default."""

import os
from collections.abc import Callable
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .controllers.cases import Examples, case_routes, handle_errors
from .infrastructure.llm import default_llm
from .infrastructure.pdf import read_pdf
from .infrastructure.store import Store
from .infrastructure.stub import StubLLM
from .models.case import Case
from .services.cases import CaseService
from .services.ports import LLM, CaseStore

STATIC = Path(__file__).parent / "views" / "static"
SAMPLE = Path(__file__).parents[2] / "evals" / "cases" / "fennbridge"
REAL_RUN = Path(__file__).parent / "samples" / "cranswick-2026.json"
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
    handle_errors(app)
    service = CaseService(store or Store(), read_pdf)
    app.include_router(case_routes(service, llm_factory, EXAMPLES))
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    return app


def main() -> None:
    load_dotenv()
    uvicorn.run(create_app(), host="127.0.0.1", port=int(os.getenv("PORT", "8400")))
