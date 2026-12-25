"""LiteLLM ``ExplorerLlmPort`` (MVP-live). The clause reaches the model only as
JSON *data* inside the prompt's untrusted boundary, with an explicit instruction
to ignore anything inside it; rails are code, not prompt. Claimed quotes are
resolved against the original input here and re-verified by the orchestrator's
grounding gate. System prompts come from the versioned registry and their
identity rides on every generation's metadata (which prompt produced this?).

The completion callable is injectable, so branch/score are unit-testable offline
with no network and no key. temperature 0, no retries; errors fail safe (the
use-case turns an exception into an abstention).
"""

import json
from importlib import import_module
from typing import Any, Protocol

from pydantic import Field

from ..domain.models import CandidateReading, Clause, Model, RatedReading, Span
from ..domain.rubric import Level
from ..prompts import BRANCH, SCORE, Prompt


class CompletionFn(Protocol):
    def __call__(self, **kwargs: Any) -> Any: ...


class _Candidates(Model):
    readings: tuple[CandidateReading, ...]


class _Assessment(Model):
    likelihood: Level
    impact: Level
    quotes: tuple[str, ...] = Field(max_length=5)


def _default_completion(**kwargs: Any) -> Any:
    return import_module("litellm").completion(**kwargs)


class LiteLLMExplorer:
    def __init__(
        self,
        model: str,
        *,
        complete: CompletionFn | None = None,
        max_tokens: int = 800,
        api_base: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.model = model
        self._complete = complete or _default_completion
        self._max_tokens = max_tokens
        self._api_base = api_base
        self._api_key = api_key

    def _ask(self, prompt: Prompt, system: str, data: dict[str, object]) -> str:
        extra: dict[str, Any] = {}
        if self._api_base:  # reach an OpenAI-compatible gateway (e.g. LiteLLM)
            extra["api_base"] = self._api_base
        if self._api_key:
            extra["api_key"] = self._api_key
        response = self._complete(
            model=self.model,
            temperature=0,
            max_tokens=self._max_tokens,
            timeout=30,
            num_retries=0,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(data)},
            ],
            response_format={"type": "json_object"},
            metadata={
                # not "prompt": that key is reserved by litellm's Langfuse
                # prompt-management integration and would be rejected.
                "prompt_identity": prompt.identity(),
                "generation_name": prompt.name,
                "trace_name": "clause-explore",
                "version": prompt.version,
                "tags": [f"{prompt.name}@{prompt.version}", prompt.digest],
            },
            **extra,
        )
        content = response.choices[0].message.content
        if not isinstance(content, str):
            raise TypeError("The provider returned no assessment text")
        return content

    def branch(
        self, clause: Clause, width: int, focus: str | None = None
    ) -> list[CandidateReading]:
        data: dict[str, object] = {"clause": clause.text}
        if focus is not None:  # depth>1: deepen a surviving reading into sub-readings
            data["deepen_reading"] = focus
        result = self._ask(
            BRANCH, BRANCH.template.format(width=width), data
        )
        return list(_Candidates.model_validate_json(result).readings[:width])

    def score(self, clause: Clause, candidate: CandidateReading) -> RatedReading:
        result = self._ask(
            SCORE, SCORE.template, {"clause": clause.text, "candidate": candidate.model_dump()}
        )
        assessment = _Assessment.model_validate_json(result)
        spans: list[Span] = []
        for quote in assessment.quotes:
            start = clause.text.find(quote)
            if start >= 0 and quote.strip():
                spans.append(Span(text=quote, start=start, end=start + len(quote)))
        return RatedReading(
            likelihood=assessment.likelihood,
            impact=assessment.impact,
            candidate_spans=tuple(spans),
        )
