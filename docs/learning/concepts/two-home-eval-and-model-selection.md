# Concept: Two-home evaluation and model selection

One dataset cannot prove both that the machinery is correct and that an
un-formalizable judgement is good. So evaluation lives in two homes.

## Track 1 - deterministic golden gate (CI, no keys)

`evals/golden.py`, asserted by `tests/test_golden.py`. With a **scripted** explorer
(fixed branch/score) and a committed **CUAD fixture** of 30 real labelled clauses,
CI hard-gates the structural guarantees:

- ungrounded span-risk = 0, grounding = 100%;
- valid typed `RiskReport`, within the width bound;
- correct abstention; an injection clause changes nothing (score, bounds, disclaimer);
- **CUAD Recall@3 = 0.80** - a measured number with a floor, not a hard 1.0. The
  misses are paraphrased / counterintuitively-labelled clauses a keyword screen
  cannot catch, which is the honest reason the model path exists.

This is the pass/fail gate. It is deterministic because the model step is scripted.

## Track 2 - model-quality lane (online, directional)

`evals/track2.py`. The Tree-of-Thoughts use-case and the **fair single-pass
baseline** (same rubric, same grounding) run over a bespoke gold set of 33
ambiguous clauses; an LLM judge decides whether each surfaced the authored riskier
reading. This measures the ToT thesis. At n=33 it is **directional, not
significant**, and the judge is the same model family as the candidates (a known
bias) - both stated in `bench/TRACK2.md`.

## Choosing a model by benchmark, not reputation (AD14)

You do not pick "the best model"; you benchmark candidates on your own eval set and
pick the cheapest that clears your bar. The funnel: define metrics first; hold a
fixed eval set; prefilter by hard constraints (cost, latency, JSON support, and
plain availability - the gateway's Claude tiers are out of credit); run the
identical harness varying only the model; decide on the Pareto frontier /
cost-per-successful-task.

`evals/track2.py` is **parameterized by model tier** and emits a quality-vs-cost
table, so "which LLM" is a reproducible artifact. The measured result (see
`bench/TRACK2.md`): the cheaper `tier-standard-azure` led on tree recall (0.909) at
the same token cost - exactly the "cheapest non-inferior tier" outcome. ToT beat
the baseline more on the weaker model (+0.121) than the stronger one (+0.031).

Rule of thumb: **hard-gate the non-negotiables** (grounding, injection-safe,
bounds) as pass/fail, then let the soft metrics (recall, faithfulness, consistency,
diversity) compete. This applies to every LLM project on the roadmap.

## See also

- `evals/golden.py` · `evals/track2.py` · `evals/depth.py` · `bench/TRACK2.md` · `bench/FINOPS.md` · `bench/DEPTH.md` · `docs/architecture.md` AD12/AD14
