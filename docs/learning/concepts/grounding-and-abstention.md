# Concept: Grounding, bounded absence, and abstention

The safety of this tool is **structural**: it does not come from trusting the
model, it comes from what the code refuses to emit.

## Grounding: a cited span must be exact

`domain/grounding.is_exact_substring(span, clause)` returns true only when
`clause.text[span.start:span.end] == span.text` (offsets in range, non-empty). The
model proposes quotes in `score(...)`; the orchestrator keeps only those that pass
this check (`candidate_spans` -> `cited_spans`). So a `span` risk can never cite a
quote the code cannot reproduce from the submitted clause. "No invented quote" is
therefore a property of the pipeline, not a hope about the model. The golden gate
asserts ungrounded-span-risk count = 0.

## The bounded absence flag (AD3)

Some legal risk is about silence ("the contract never caps liability"). That is
not groundable in a span, so an unbounded "it's missing X" flag would reopen the
hallucination hole. The compromise in `application/explore.ExploreClause`:

- an `absence` risk is emitted **only** for an expected CUAD category that has no
  matching span (the expected set is passed in, never invented);
- **at most one** per report, **score-capped** (`likelihood="low"`), and always
  ranked **after** every grounded span risk, so it can never outrank verified text;
- labelled "unverified".

## Abstention: the weakest safe bar (`domain/abstain.py`)

The tool abstains iff **no surviving risk cites any valid substring**. Empty or
non-clause input abstains before any model call. A grounded risk with even a low
score keeps the report alive; only genuine absence of support triggers abstention.
This avoids two failures at once: guessing when nothing grounds, and over-abstaining
when a subtle but real reading exists.

## Why this matters for the thesis (AD4)

There is **no equivalence gate** and no deterministic verdict anchor, because
interpretation is not formalizable. The split instead is:

- the **cited span is a grounded fact** (checkable),
- the **score is an avowed advisory judgement** (never a fact of record).

A `HumanReview` is always the decision of record; the output is non-binding and
carries "not legal advice". The value is not "the agent decides" - it is that when
it is wrong, you can see exactly which text it leaned on.

## See also

- `src/.../domain/grounding.py` · `domain/abstain.py` · `domain/categories.py` · `application/explore.py` · `docs/architecture.md` AD3/AD4
