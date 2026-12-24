# FinOps: Tree-of-Thoughts vs the fair single-pass baseline

The question is not "is the tree better" but "is the extra cost worth it". The
two paths share the same grounding gate and rubric; only the search differs.

## Call structure (deterministic, independent of the model)

For a width `W` (default 3), depth 1:

| Path | Branch calls | Score calls | Total LLM calls |
|------|--------------|-------------|-----------------|
| Tree of Thoughts | 1 (returns up to `W`) | `W` | `1 + W` (4 at W=3) |
| Single-pass baseline | 1 (width 1) | 1 | 2 |

So the tree costs roughly `(1 + W) / 2` the calls of the baseline - about 2x at
`W = 3`. Token cost scales with the clause length (sent each call) plus the small
fixed prompt; `CountingCompletion` records `prompt_tokens + completion_tokens` per
call for an exact figure.

## How the real numbers are produced

`CountingCompletion` wraps the LiteLLM completion and accumulates usage; the
comparative harness runs both paths through separate counters on the same clause.
The online Track-2 run (opt-in, Azure tier - the Claude tiers are out of credit)
fills in the measured tokens and the quality delta per model, so the decision is
**cost per surfaced riskier reading**, not calls alone. This is the FinOps half of
the model-selection benchmark applied to every tier under test.

## The honest framing

The tree buys **nothing** structurally offline (both paths are grounded or both
abstain); its cost is a **quality bet** that exploring several readings surfaces a
riskier one than a single best-effort pass. Track 2 measures whether that bet pays
off, and at this scale the finding is directional.
