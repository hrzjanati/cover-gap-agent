"""What the use cases need from the outside world. `infrastructure` provides it."""

from collections.abc import Callable
from typing import Protocol, TypeVar

from pydantic import BaseModel

from ..models.case import Case
from ..models.schemas import Document, Usage

MAX_FILE_BYTES = 25 * 1024 * 1024
T = TypeVar("T", bound=BaseModel)


class ModelError(RuntimeError):
    """The model provider failed. The message is safe to show."""


class DocumentError(ValueError):
    """A file cannot be read. The message is safe to show."""


class LLM(Protocol):
    name: str

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]: ...


class CaseStore(Protocol):
    def save(self, case: Case) -> None: ...
    def get(self, case_id: str) -> Case | None: ...
    def list(self) -> list[Case]: ...
    def delete(self, case_id: str) -> None: ...


ReadDocument = Callable[[bytes, str, str], Document]  # data, file name, document id
