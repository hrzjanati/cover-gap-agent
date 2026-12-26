"""Use cases around a case: analyse, review, sign off, delete."""

import threading
from collections.abc import Callable
from uuid import uuid4

from ..models.case import Case
from ..models.schemas import Decision
from .analysis import WORKERS, analyse
from .ports import LLM, CaseStore, ModelError, ReadDocument
from .progress import Progress


class NotFoundError(LookupError):
    pass


class ConflictError(RuntimeError):
    """The request is valid, but not in the current state."""


class CaseService:
    def __init__(self, store: CaseStore, read_document: ReadDocument):
        self.store = store
        self.read_document = read_document
        self.progress = Progress(WORKERS)
        self.busy = threading.Lock()  # one analysis at a time keeps memory and spend bounded

    def list_cases(self) -> list[Case]:
        return self.store.list()

    def get(self, case_id: str) -> Case:
        case = self.store.get(case_id)
        if case is None:
            raise NotFoundError("Case not found")
        return case

    def create(
        self, company: str, files: list[tuple[str, bytes]], make_llm: Callable[[], LLM]
    ) -> Case:
        documents = [
            self.read_document(data, name, f"D{i}") for i, (name, data) in enumerate(files, 1)
        ]
        if not self.busy.acquire(blocking=False):
            raise ConflictError("Another analysis is running")
        error = "The analysis failed"
        self.progress.start()
        try:
            analysis = analyse(documents, make_llm(), self.progress)
            case = Case(company=company, documents=documents, analysis=analysis)
            self.store.save(case)
            error = None
            return case
        except ModelError as exc:
            error = str(exc)
            raise
        finally:
            self.progress.finish(error)
            self.busy.release()

    def open_copy(self, saved: Case) -> Case:
        case = saved.model_copy(update={"id": uuid4().hex})
        self.store.save(case)
        return case

    def decide(self, case_id: str, finding_id: str, decision: Decision, note: str) -> Case:
        case = self.get(case_id)
        if not case.decide(finding_id, decision, note):
            raise NotFoundError("Finding not found")
        self.store.save(case)
        return case

    def approve(self, case_id: str) -> Case:
        case = self.get(case_id)
        if not case.approve():
            raise ConflictError("Review every finding before signing off")
        self.store.save(case)
        return case

    def approved(self, case_id: str) -> Case:
        case = self.get(case_id)
        if case.approved_at is None:
            raise ConflictError("The report is available after broker sign-off")
        return case

    def delete(self, case_id: str) -> None:
        self.get(case_id)
        self.store.delete(case_id)
