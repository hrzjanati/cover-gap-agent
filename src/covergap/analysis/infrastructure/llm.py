"""The only module that talks to a model provider."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from types import ModuleType

import anthropic
import openai
from pydantic import BaseModel, ValidationError

from covergap.analysis.models.schemas import Usage
from covergap.analysis.services.ports import LLM, ModelError, T

CLAUDE_MODEL = "claude-opus-5-6"
DEEPSEEK_MODEL = "deepseek-v4.1-flash"
AVALAI_URL = "https://api.avalai.ir/v1"


def strict_schema(schema: type[BaseModel]) -> dict:
    """Close every object, as strict JSON Schema output requires."""
    root = schema.model_json_schema()
    for node in [root, *root.get("$defs", {}).values()]:
        if node.get("type") == "object":
            node["additionalProperties"] = False
            node["required"] = list(node["properties"])
            for field in node["properties"].values():
                field.pop("default", None)
    return root


@contextmanager
def provider_errors(sdk: ModuleType, provider: str) -> Iterator[None]:
    """Both SDKs name their errors alike. Turn them into messages that are safe to show."""
    try:
        yield
    except sdk.AuthenticationError as exc:
        raise ModelError(
            "key_rejected", f"{provider} rejected the API key.", provider=provider
        ) from exc
    except sdk.RateLimitError as exc:
        raise ModelError(
            "rate_limited", f"{provider} is rate limited or out of credit.", provider=provider
        ) from exc
    except sdk.APIStatusError as exc:
        raise ModelError(
            "provider_status",
            f"{provider} returned {exc.status_code}.",
            provider=provider,
            status=exc.status_code,
        ) from exc
    except sdk.APIConnectionError as exc:
        raise ModelError(
            "unreachable", f"{provider} could not be reached.", provider=provider
        ) from exc


def unusable(reason: str) -> ModelError:
    return ModelError(
        "unusable_output", f"The model gave no usable output ({reason}).", reason=reason
    )


class ClaudeLLM:
    def __init__(self, model: str = CLAUDE_MODEL, effort: str = "medium"):
        self.name = model
        self.effort = effort
        self.client = anthropic.Anthropic()

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]:
        usage = Usage()
        reason = "unknown"
        for _ in range(2):  # a schema failure can succeed when sent again
            try:
                with (
                    provider_errors(anthropic, "The Claude API"),
                    self.client.beta.messages.stream(
                        model=self.name,
                        max_tokens=64000,
                        system=system,
                        messages=[{"role": "user", "content": prompt}],
                        output_config={"effort": self.effort},
                        output_format=schema,
                        betas=["server-side-fallback-2026-07-01"],
                        fallbacks="default",
                    ) as stream,
                ):
                    message = stream.get_final_message()
            except ValidationError:
                reason = "output did not match the schema"
                continue
            except TypeError as exc:  # the SDK raises this when it finds no credentials
                if "authentication method" not in str(exc):
                    raise
                raise ModelError(
                    "no_credentials", "No Claude API credentials found. See the README."
                ) from exc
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
        raise unusable(reason)


class AvalAILLM:
    """DeepSeek through AvalAI's OpenAI-compatible Chat Completions endpoint."""

    def __init__(self, model: str = DEEPSEEK_MODEL):
        self.name = model
        self.client = openai.OpenAI(
            api_key=os.environ["AVALAI_API_KEY"], base_url=AVALAI_URL, timeout=300
        )

    def structured(self, system: str, prompt: str, schema: type[T]) -> tuple[T, Usage]:
        usage = Usage()
        reason = "unknown"
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema.__name__,
                "strict": True,
                "schema": strict_schema(schema),
            },
        }
        for _ in range(2):
            with provider_errors(openai, "AvalAI"):
                reply = self.client.chat.completions.create(
                    model=self.name,
                    max_tokens=32000,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    response_format=response_format,
                )
            if reply.usage:
                usage = usage.add(
                    Usage(
                        input_tokens=reply.usage.prompt_tokens,
                        output_tokens=reply.usage.completion_tokens,
                        calls=1,
                    )
                )
            choice = reply.choices[0]
            if choice.finish_reason != "stop":
                reason = str(choice.finish_reason)
                continue
            try:  # the gateway's schema support is not a guarantee, so validate here
                return schema.model_validate_json(choice.message.content or ""), usage
            except ValidationError:
                reason = "output did not match the schema"
        raise unusable(reason)


def default_llm() -> LLM:
    model = os.getenv("COVERGAP_MODEL")
    if os.getenv("AVALAI_API_KEY"):
        return AvalAILLM(model or DEEPSEEK_MODEL)
    return ClaudeLLM(model or CLAUDE_MODEL)
