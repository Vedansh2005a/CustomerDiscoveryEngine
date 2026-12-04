"""Pluggable LLM providers. Selected with CDE_LLM_PROVIDER; keys come from env vars only.

The Sarvam AI models are deliberately NOT wired in: Sarvam is the *target* being researched, not the backend.
In this build the LLM is used for one optional step: a semantic second-pass in review agents (see agents/base.py).
Working-agent extraction is deterministic so that every claim can be traced to a quote.
"""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(Exception):
    pass


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    def cost(self, price_in: float, price_out: float) -> float:
        return (self.input_tokens * price_in + self.output_tokens * price_out) / 1_000_000


class LLMProvider(ABC):
    name = "base"

    def __init__(self) -> None:
        self.usage = Usage()

    @abstractmethod
    def _complete(self, system: str, user: str) -> tuple[str, int, int]:
        """Return (text, input_tokens, output_tokens)."""

    def structured(self, schema: type[T], system: str, user: str, max_parse_retries: int = 2) -> T:
        sys2 = system + "\nReturn ONLY a JSON object matching this JSON Schema, no prose:\n" + json.dumps(schema.model_json_schema())
        last_err = ""
        for _ in range(max_parse_retries + 1):
            text, tin, tout = self._complete(sys2, user + (f"\nPrevious output was invalid: {last_err}" if last_err else ""))
            self.usage.calls += 1
            self.usage.input_tokens += tin
            self.usage.output_tokens += tout
            m = re.search(r"\{.*\}", text, re.S)
            try:
                return schema.model_validate_json(m.group(0) if m else text)
            except (ValidationError, ValueError) as e:
                last_err = str(e)[:300]
        raise LLMUnavailable(f"LLM output failed schema validation after retries: {last_err}")


class NullProvider(LLMProvider):
    name = "none"

    def _complete(self, system: str, user: str):  # pragma: no cover - trivial
        raise LLMUnavailable("No LLM provider configured (CDE_LLM_PROVIDER=none).")


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str | None, model: str, client=None):
        super().__init__()
        if client is None:
            if not api_key:
                raise LLMUnavailable("ANTHROPIC_API_KEY is not set.")
            import anthropic
            client = anthropic.Anthropic(api_key=api_key)
        self.client, self.model = client, model

    def _complete(self, system, user):
        r = self.client.messages.create(model=self.model, max_tokens=4096, system=system, messages=[{"role": "user", "content": user}])
        return "".join(b.text for b in r.content if getattr(b, "type", "") == "text"), r.usage.input_tokens, r.usage.output_tokens


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str | None, model: str, client=None):
        super().__init__()
        if client is None:
            if not api_key:
                raise LLMUnavailable("OPENAI_API_KEY is not set.")
            import openai
            client = openai.OpenAI(api_key=api_key)
        self.client, self.model = client, model

    def _complete(self, system, user):
        r = self.client.chat.completions.create(model=self.model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        return r.choices[0].message.content or "", r.usage.prompt_tokens, r.usage.completion_tokens


def get_llm(settings) -> LLMProvider:
    p = settings.llm_provider.lower()
    if p == "none":
        return NullProvider()
    if p == "anthropic":
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model or "claude-sonnet-5-5")
    if p == "openai":
        return OpenAIProvider(settings.openai_api_key, settings.llm_model or "gpt-4o")
    raise LLMUnavailable(f"Unknown LLM provider: {p}")
