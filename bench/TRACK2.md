# Track-2: Tree-of-Thoughts vs the fair single-pass baseline

Model-quality lane (S8.2), run live on the shared LiteLLM gateway. This is the
**model-selection benchmark** (AD14): the same gold set across model tiers, so the
model choice is a reproducible artifact rather than a reputation call.

## Setup

- **Gold set:** 33 ambiguous clauses (CUAD text, authored riskier reading + criterion). Directional, not significant.
- **Metric:** recall of the authored riskier reading, judged by an LLM (found iff any surfaced reading captures it).
- **Judge:** `tier-premium-azure` (the strongest available; the Claude tiers are out of credit).
- **Candidates:** `tier-standard-azure`, `tier-premium-azure`. `tier-opensource` was **excluded - its backend was down** (APIConnectionError) at run time, which is itself the kind of availability prefilter the model-selection rule is about.
- **Date:** 2026-12-24. temperature 0.

## Result

| Model | Tree recall | Baseline recall | Lift | Tree tokens | Baseline tokens | Errors |
|-------|-------------|-----------------|------|-------------|-----------------|--------|
| `tier-standard-azure` | **0.909** (30/33) | 0.788 (26/33) | **+0.121** | 34,555 | 15,547 | 0 |
| `tier-premium-azure` | 0.879 (29/33) | 0.848 (28/33) | +0.031 | 34,287 | 15,540 | 0 |

## Reading it

- **ToT earns a lift, and it is larger on the weaker model** (+12 pts on standard vs +3 pts on premium). That is the intuitive result: a stronger single-pass model already catches the riskier reading, so it has less to gain from exploration.
- **The cheapest tier wins.** `tier-standard-azure` has the highest tree recall (0.909) at essentially the same token cost as premium and a lower per-token price. Per the model-selection rule, you pick the cheapest tier that passes the hard gate and is non-inferior on quality - here it is not just non-inferior, it leads.
- **Cost of the tree:** ~2.2x the baseline's tokens (one branch call + `W` score calls vs two calls), consistent with `bench/FINOPS.md`.

## Honest limitations

- **n = 33 is directional, not significant.** Treat the ranking as a signal, not a verdict.
- **Azure-judging-Azure.** The judge is the same family as the candidates, and `tier-premium-azure` judges its own output - a known judge-bias risk. A neutral stronger judge (e.g. a Claude tier) would be better once credit returns.
- **Single-author labels.** The riskier readings are one author's judgement; the gold set says so and recommends an independent sanity check.
- **Hard gate unchanged.** Track-1 (grounding = 0 invented, bounds, abstention, injection-safe) remains the non-negotiable pass/fail in CI; this table is the soft, online comparison only.

## Reproduce

```sh
# needs LITELLM_API_KEY + LITELLM_BASE_URL (and, for tracing, an API path reachable past any WAF)
TRACK2_TIERS="openai/tier-standard-azure,openai/tier-premium-azure" \
TRACK2_JUDGE="openai/tier-premium-azure" \
uv run --extra live python -m evals.track2
```
