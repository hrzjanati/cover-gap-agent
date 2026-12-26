"""Use cases around a case: analyse, review, sign off, delete."""

import logging
import threading
from collections.abc import Callable
from uuid import uuid4

from covergap.analysis.models.schemas import Decision
from covergap.analysis.services.analysis import WORKERS, analyse, read_documents
from covergap.analysis.services.ports import LLM, ReadDocument
from covergap.analysis.services.progress import Progress
from covergap.cases.models.case import Case
from covergap.cases.services.ports import CaseStore
from covergap.helpers.errors import AppError

logger = logging.getLogger(__name__)


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    """The request is valid, but not in the current state."""


class AnalysisFailedError(AppError):
    """Something unexpected. The details are in the log, not in the reply."""


class CaseService:
    def __init__(self, store: CaseStore, read_document: ReadDocument):
        self.store = store
        self.read_document = read_document
        self.progress = Progress(WORKERS)
        self.busy = threading.Lock()  # one analysis at a time keeps parsing and spend bounded
        self.changing = threading.Lock()  # a change is load, edit, save: two at once lose one

    def list_cases(self) -> list[Case]:
        return self.store.list()

    def get(self, case_id: str) -> Case:
        case = self.store.get(case_id)
        if case is None:
            raise NotFoundError("case_not_found", "Case not found")
        return case

    def create(
        self, company: str, files: list[tuple[str, bytes]], make_llm: Callable[[], LLM]
    ) -> Case:
        if not self.busy.acquire(blocking=False):
            raise ConflictError("analysis_running", "Another analysis is running")
        error = result = None
        self.progress.start()
        try:
            documents = read_documents(files, self.read_document)
            analysis = analyse(documents, make_llm(), self.progress)
            case = Case(company=company, documents=documents, analysis=analysis)
            self.store.save(case)
            result = {"id": case.id, "company": case.company}
            return case
        except AppError as exc:
            error = exc.payload()
            raise
        except Exception as exc:
            logger.exception("Analysis failed")
            failure = AnalysisFailedError("analysis_failed", "The analysis failed")
            error = failure.payload()
            raise failure from exc
        finally:
            self.progress.finish(error, result)
            self.busy.release()

    def open_copy(self, saved: Case) -> Case:
        case = saved.model_copy(update={"id": uuid4().hex})
        self.store.save(case)
        return case

    def decide(self, case_id: str, finding_id: str, decision: Decision, note: str) -> Case:
        with self.changing:
            case = self.get(case_id)
            if not case.decide(finding_id, decision, note):
                raise NotFoundError("finding_not_found", "Finding not found")
            self.store.save(case)
            return case

    def approve(self, case_id: str) -> Case:
        with self.changing:
            case = self.get(case_id)
            if not case.approve():
                raise ConflictError("review_unfinished", "Review every finding before signing off")
            self.store.save(case)
            return case

    def approved(self, case_id: str) -> Case:
        case = self.get(case_id)
        if case.approved_at is None:
            raise ConflictError("not_signed_off", "The report is available after broker sign-off")
        return case

    def delete(self, case_id: str) -> None:
        with self.changing:
            self.get(case_id)
            self.store.delete(case_id)
