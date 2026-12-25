# E10: depth>1 vs fan-out - the honest finding

The ToT premise is that *deepening* a promising thought beats a flat fan-out. We
built depth>1 once (in the same bounded loop, `Bounds.depth`) and measured it
against fan-out at matched leaf budget, rather than assuming it helps.

## Setup

- `evals/depth.py`, live on `tier-standard-azure` (the Track-2 winner), judged by
  `tier-premium-azure`, over the 33-clause gold set. Date 2026-12-25.
- **fan-out:** `Bounds(width=4, depth=1)` - 4 readings in one level.
- **depth:** `Bounds(width=2, depth=2)` - 2 readings, each deepened into 2 sub-readings.

## Result

| Strategy | Recall of riskier reading | Tokens | Errors |
|----------|---------------------------|--------|--------|
| fan-out (W=4, D=1) | **0.939** (31/33) | 44,579 | 0 |
| depth (W=2, D=2) | 0.788 (26/33) | 78,355 | 2 |

**Verdict: fan-out wins. Depth>1 is NOT kept as the default.**

## Why (interpretation)

Depth cost ~1.8x the tokens and scored *lower*. For single-clause risk, the
riskier reading is usually a **different axis** elsewhere in the clause, not a
refinement of the first reading the model picked. Fan-out spends its budget on
**breadth** (more distinct axes), which is exactly what finds that other risk;
depth spends budget narrowing one axis, so it can miss the clause's other risks.
Breadth beats depth when risks are distributed across the text rather than nested.

## Decision

Depth>1 stays in the codebase as a bounded, opt-in capability (`Bounds.depth`), but
the default and the shipped pipeline use depth 1 (fan-out). This is the AD2 contract:
built once, measured, kept only if it beats fan-out - and here it does not. A
negative result, reported honestly, is still a result: it tells you where *not* to
spend tokens.

## Caveats

Directional (n=33, same-family judge). A different task shape - e.g. a long
multi-section document where risks genuinely nest - could flip this; the capability
is retained so that experiment is one `Bounds(depth=...)` away.
