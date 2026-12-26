"""What the analysis needs from the outside world. `infrastructure` provides it."""

from collections.abc import Callable
from typing import Protocol, TypeVar

from pydantic import BaseModel

from covergap.analysis.models.schemas import Document, Usage
from covergap.helpers.errors import AppError

MAX_FILE_BYTES = 25 * 1024 * 1024
T = TypeVar("T", bound=BaseModel)


class ModelError(AppError):
    """The model provider failed."""


class DocumentError(AppError):
    """A file cannot be read."""


class LLM(Protocol):
    name: str

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]: ...


ReadDocument = Callable[[bytes, str, str], Document]  # data, file name, document id
