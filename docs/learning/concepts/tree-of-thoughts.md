# Concept: Tree of Thoughts (ToT)

## What it is

A reasoning pattern: instead of one answer in a single pass, the model produces
several candidate thoughts (**branch**), each is **scored**, weak ones are
**pruned**, and promising ones can be explored further (**depth**). It generalizes
chain-of-thought (one linear path) into a branching search. Source: Yao et al.,
"Tree of Thoughts" (2023).

## How it maps to this codebase

The three steps are the pipeline in `application/orchestrator.py`
(`BoundedLoopOrchestrator`):

1. **Branch** - `ExplorerLlmPort.branch(clause, width, focus)` proposes up to `W`
   readings, each on a different `diversity_axis`.
2. **Score + ground** - `ExplorerLlmPort.score(...)` rates likelihood/impact, and
   `domain/grounding.is_exact_substring` keeps only quotes that are exact
   substrings of the clause (see [grounding](grounding-and-abstention.md)).
3. **Prune** - `domain/prune.prune` drops ungrounded branches and collapses
   near-duplicates (diversity by dedupe).

The explored tree is `RiskReport.explored_tree`; the ranked survivors are
`RiskReport.risks`.

## Why a plain loop, not a graph (AD1)

ToT here is a bounded fan-out with no durability, human-in-the-loop, or streaming
need, so a `StateGraph` would add surface for zero gain. The orchestrator is pure
logic behind an `OrchestratorPort`; a LangGraph adapter could replace it later if
streaming/checkpointing ever earns it. This is the roadmap's "lowest layer that
works" rule.

## Depth (E10)

`Bounds.depth > 1` deepens each surviving reading in the *same* loop:
`branch(clause, width, focus=parent.reading)` asks for sub-readings that refine the
parent. Depth was built once and measured against fan-out at equal budget (see
`evals/depth.py` and `bench/DEPTH.md`); it is kept only if it wins. Building it to
measure, rather than assuming it helps, is the honest version of "the tree must
earn its name".

## The thesis and its honest test

The bet is that exploring several readings surfaces a *riskier* interpretation a
single pass misses (e.g. "the liability cap excludes indemnity, so that exposure
is uncapped"). Whether it does is a model-quality question, not a structural one,
so it is measured online (Track 2) against a fair single-pass baseline, never
claimed by construction. See
[two-home evaluation](two-home-eval-and-model-selection.md).

## See also

- `docs/architecture.md` AD1, AD2, AD6 · `src/.../application/orchestrator.py` · `src/.../application/baseline.py`
