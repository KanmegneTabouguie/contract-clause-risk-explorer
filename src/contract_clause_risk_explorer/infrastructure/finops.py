"""FinOps: a completion wrapper that records token usage per call, so the cost of
the tree can be measured against the single-pass baseline. It satisfies the same
``CompletionFn`` shape, so it slots transparently in front of any explorer.
"""

from typing import Any

from ..domain.models import Model


class Usage(Model):
    model: str
    prompt_tokens: int
    completion_tokens: int

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class CountingCompletion:
    """Wraps a completion callable and accumulates token usage from each response."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.usages: list[Usage] = []

    def __call__(self, **kwargs: Any) -> Any:
        response = self._inner(**kwargs)
        usage = getattr(response, "usage", None)
        self.usages.append(
            Usage(
                model=str(kwargs.get("model", "")),
                prompt_tokens=int(getattr(usage, "prompt_tokens", 0) or 0),
                completion_tokens=int(getattr(usage, "completion_tokens", 0) or 0),
            )
        )
        return response

    @property
    def calls(self) -> int:
        return len(self.usages)

    @property
    def total_tokens(self) -> int:
        return sum(u.total for u in self.usages)
