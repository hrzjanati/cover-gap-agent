"""Routes for cases, the running analysis and the examples."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field, StringConstraints

from covergap.analysis.models.schemas import Decision
from covergap.analysis.services.ports import LLM, MAX_FILE_BYTES, DocumentError, ModelError
from covergap.cases.models.case import Case
from covergap.cases.services.cases import (
    AnalysisFailedError,
    CaseService,
    ConflictError,
    NotFoundError,
)
from covergap.cases.views.report import render
from covergap.helpers.errors import AppError

MAX_FILES = 6
STATUS = {
    NotFoundError: 404,
    ConflictError: 409,
    DocumentError: 422,
    AnalysisFailedError: 500,
    ModelError: 502,
}


class Review(BaseModel):
    decision: Decision
    broker_note: str = Field(default="", max_length=2000)


@dataclass(frozen=True)
class Examples:
    """The two cases that open without an API key."""

    company: str
    files: Callable[[], list[tuple[str, bytes]]]
    make_llm: Callable[[], LLM]
    saved_run: Callable[[], Case]


def handle_errors(app: FastAPI) -> None:
    def reply(_: Request, exc: AppError) -> JSONResponse:
        status = next(code for kind, code in STATUS.items() if isinstance(exc, kind))
        return JSONResponse(exc.payload(), status)

    for kind in STATUS:
        app.add_exception_handler(kind, reply)


def case_routes(service: CaseService, make_llm: Callable[[], LLM], examples: Examples) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/progress")
    def get_progress():
        return service.progress.snapshot()

    @router.get("/cases")
    def list_cases():
        return [
            {
                "id": c.id,
                "company": c.company,
                "created_at": c.created_at,
                "approved": c.approved_at is not None,
                "findings": len(c.analysis.findings),
            }
            for c in service.list_cases()
        ]

    @router.post("/cases", status_code=201)
    def create_case(
        company: Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), Form()
        ],
        files: Annotated[list[UploadFile], File()],
    ) -> Case:
        if len(files) > MAX_FILES:
            raise DocumentError(
                "too_many_files", f"Upload at most {MAX_FILES} files", limit=MAX_FILES
            )
        uploads = [
            (f.filename or f"document-{i}.pdf", f.file.read(MAX_FILE_BYTES + 1))
            for i, f in enumerate(files, 1)
        ]
        return service.create(company, uploads, make_llm)

    @router.post("/sample", status_code=201)
    def open_fictional_example() -> Case:
        files = examples.files()
        if not files:
            raise NotFoundError("sample_missing", "Sample files are not installed")
        return service.create(examples.company, files, examples.make_llm)

    @router.post("/sample/real", status_code=201)
    def open_real_example() -> Case:
        """A saved model run on a public report. Page text is left out, so quotes link to the PDF."""
        return service.open_copy(examples.saved_run())

    @router.get("/cases/{case_id}")
    def get_case(case_id: str) -> Case:
        return service.get(case_id)

    @router.delete("/cases/{case_id}", status_code=204)
    def delete_case(case_id: str) -> None:
        service.delete(case_id)

    @router.patch("/cases/{case_id}/findings/{finding_id}")
    def review_finding(case_id: str, finding_id: str, body: Review) -> Case:
        return service.decide(case_id, finding_id, body.decision, body.broker_note)

    @router.post("/cases/{case_id}/approve")
    def approve_case(case_id: str) -> Case:
        return service.approve(case_id)

    @router.get("/cases/{case_id}/report.md", response_class=PlainTextResponse)
    def get_report(case_id: str) -> str:
        return render(service.approved(case_id))

    return router
