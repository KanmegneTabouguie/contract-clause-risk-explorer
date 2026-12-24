"""Abstention (pure) - the weakest safe bar. The tool refuses to guess: it
abstains iff no surviving branch is a grounded ``span`` risk. An ``absence``
branch cites nothing, so it never on its own lifts the bar; empty or
non-clause input abstains before any model call.
"""

from .models import Branch

EMPTY = "No text submitted."
NO_GROUNDED = "No reading has verified support in this clause; referred to a human."


def is_groundable_input(text: str) -> bool:
    return bool(text.strip())


def surviving_span_risks(tree: tuple[Branch, ...]) -> tuple[Branch, ...]:
    return tuple(
        b for b in tree if b.kept and b.kind == "span" and b.cited_spans
    )


def abstain_reason(text: str, tree: tuple[Branch, ...]) -> str | None:
    """The reason to abstain, or ``None`` when at least one grounded risk survives."""
    if not is_groundable_input(text):
        return EMPTY
    if not surviving_span_risks(tree):
        return NO_GROUNDED
    return None
