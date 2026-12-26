"""The only module that talks to a model provider."""

import os
from typing import Protocol, TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from .schemas import Usage

T = TypeVar("T", bound=BaseModel)
MODEL = os.getenv("COVERGAP_MODEL", "claude-opus-5-6")


class ModelError(RuntimeError):
    pass


class LLM(Protocol):
    name: str

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]: ...


class ClaudeLLM:
    def __init__(self, model: str = MODEL, effort: str = "medium"):
        self.name = model
        self.effort = effort
        self.client = anthropic.Anthropic()

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]:
        usage = Usage()
        reason = "unknown"
        for _ in range(2):  # a schema failure can succeed when sent again
            try:
                with self.client.beta.messages.stream(
                    model=self.name,
                    max_tokens=64000,
                    system=system,
                    messages=[{"role": "user", "content": prompt}],
                    output_config={"effort": self.effort},
                    output_format=schema,
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                ) as stream:
                    message = stream.get_final_message()
            except ValidationError:
                reason = "output did not match the schema"
                continue
            except TypeError as exc:  # the SDK raises this when it finds no credentials
                if "authentication method" not in str(exc):
                    raise
                raise ModelError("No Claude API credentials found. See the README.") from exc
            except anthropic.AuthenticationError as exc:
                raise ModelError("The Claude API rejected the credentials.") from exc
            except anthropic.RateLimitError as exc:
                raise ModelError("The Claude API is rate limited. Try again later.") from exc
            except anthropic.APIStatusError as exc:
                raise ModelError(f"The Claude API returned {exc.status_code}.") from exc
            except anthropic.APIConnectionError as exc:
                raise ModelError("The Claude API could not be reached.") from exc
            usage = usage.add(
                Usage(
                    input_tokens=message.usage.input_tokens,
                    output_tokens=message.usage.output_tokens,
                    calls=1,
                )
            )
            if message.stop_reason == "end_turn" and message.parsed_output is not None:
                return message.parsed_output, usage
            reason = str(message.stop_reason)
            if reason != "schema_enforcement_failed":
                break
        raise ModelError(f"The model gave no usable output ({reason}).")
