"""HTTP API and static interface. Single user, bound to localhost by default."""

import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .graph import WORKERS, analyse
from .ingest import MAX_BYTES, IngestError, read_pdf
from .llm import ModelError, default_llm
from .progress import Progress
from .report import render
from .schemas import Decision, Document
from .store import Case, Store
from .stub import StubLLM

STATIC = Path(__file__).parent / "static"
SAMPLE = Path(__file__).parents[2] / "evals" / "cases" / "fennbridge"
REAL_RUN = Path(__file__).parent / "samples" / "cranswick-2026.json"
MAX_FILES = 6


class Review(BaseModel):
    decision: Decision
    broker_note: str = Field(default="", max_length=2000)


def create_app(store: Store | None = None, llm_factory=default_llm) -> FastAPI:
    app = FastAPI(title="Cover gap agent")
    hosts = os.getenv("COVERGAP_HOSTS", "localhost,127.0.0.1,testserver").split(",")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    store = store or Store()
    busy = threading.Lock()  # one analysis at a time keeps memory and spend bounded
    progress = Progress(WORKERS)

    def load(case_id: str) -> Case:
        case = store.get(case_id)
        if case is None:
            raise HTTPException(404, "Case not found")
        return case

    def run(company: str, documents: list[Document], make_llm) -> Case:
        if not busy.acquire(blocking=False):
            raise HTTPException(409, "Another analysis is running")
        error = "The analysis failed"
        progress.start()
        try:
            analysis = analyse(documents, make_llm(), progress)
            case = Case(company=company, documents=documents, analysis=analysis)
            store.save(case)
            error = None
            return case
        except ModelError as exc:
            error = str(exc)
            raise HTTPException(502, error) from exc
        finally:
            progress.finish(error)
            busy.release()

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/progress")
    def get_progress():
        return progress.snapshot()

    @app.get("/api/cases")
    def list_cases():
        return [
            {
                "id": c.id,
                "company": c.company,
                "created_at": c.created_at,
                "approved": c.approved_at is not None,
                "findings": len(c.analysis.findings),
            }
            for c in store.list()
        ]

    @app.post("/api/cases", status_code=201)
    def create_case(
        company: Annotated[str, Form(min_length=1, max_length=200)],
        files: Annotated[list[UploadFile], File()],
    ) -> Case:
        if len(files) > MAX_FILES:
            raise HTTPException(422, f"Upload at most {MAX_FILES} files")
        try:
            documents = [
                read_pdf(f.file.read(MAX_BYTES + 1), f.filename or f"document-{i}.pdf", f"D{i}")
                for i, f in enumerate(files, start=1)
            ]
        except IngestError as exc:
            raise HTTPException(422, str(exc)) from exc
        return run(company, documents, llm_factory)

    @app.post("/api/sample", status_code=201)
    def create_sample() -> Case:
        paths = sorted(SAMPLE.glob("*.pdf"))
        if not paths:
            raise HTTPException(404, "Sample files are not installed")
        documents = [read_pdf(p.read_bytes(), p.name, f"D{i}") for i, p in enumerate(paths, 1)]
        return run("Fennbridge Foods Ltd (fictional)", documents, StubLLM)

    @app.post("/api/sample/real", status_code=201)
    def open_real_run() -> Case:
        """A saved model run on a public report. Page text is left out, so quotes link to the PDF."""
        saved = Case.model_validate_json(REAL_RUN.read_text())
        case = saved.model_copy(update={"id": uuid4().hex})
        store.save(case)
        return case

    @app.get("/api/cases/{case_id}")
    def get_case(case_id: str) -> Case:
        return load(case_id)

    @app.delete("/api/cases/{case_id}", status_code=204)
    def delete_case(case_id: str) -> None:
        load(case_id)
        store.delete(case_id)

    @app.patch("/api/cases/{case_id}/findings/{finding_id}")
    def review(case_id: str, finding_id: str, body: Review) -> Case:
        case = load(case_id)
        finding = next((f for f in case.analysis.findings if f.id == finding_id), None)
        if finding is None:
            raise HTTPException(404, "Finding not found")
        finding.decision, finding.broker_note = body.decision, body.broker_note.strip()
        case.approved_at = None  # any change needs a fresh sign-off
        store.save(case)
        return case

    @app.post("/api/cases/{case_id}/approve")
    def approve(case_id: str) -> Case:
        case = load(case_id)
        if any(f.decision is Decision.PENDING for f in case.analysis.findings):
            raise HTTPException(409, "Review every finding before signing off")
        case.approved_at = datetime.now(UTC)
        store.save(case)
        return case

    @app.get("/api/cases/{case_id}/report.md", response_class=PlainTextResponse)
    def report(case_id: str) -> str:
        case = load(case_id)
        if case.approved_at is None:
            raise HTTPException(409, "The report is available after broker sign-off")
        return render(case)

    return app


def main() -> None:
    load_dotenv()
    uvicorn.run(create_app(), host="127.0.0.1", port=int(os.getenv("PORT", "8400")))
