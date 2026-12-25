# Judge calibration (human vs LLM judge)

The LLM judge that scores Track-2 (`riskier_reading_found`) is only trustworthy once a
human has checked it. This is that check.

## Method

`evals/calibration.py` runs the real pipeline + the judge on a sample, captures the
clause, the authored riskier reading, the surfaced readings and the judge's verdict, and
a human marks their own call. The human scores are pushed to Langfuse as `human_found`,
sitting **next to** the judge's `riskier_reading_found` on the same run items - so
judge-vs-human is visible in the dashboard, which is the canonical home for human
annotation (the local worksheet is only a quick mirror).

## Result (2026-12-25)

- Sample: first **10** gold clauses, run `tot-tier-standard-azure`, judge `tier-premium-azure`.
- Judge: 9 "found", 1 "not found" (gold-09, where the surfaced readings never reach the
  change-of-control / deal-blocker framing).
- **Human agreement: 10 / 10 (1.00)** - the human agreed with every judge verdict,
  including the single "not found".

In Langfuse: `human_found` = 10 scores (sum 10) alongside `riskier_reading_found`.

## What this does and does not establish

- **Does:** upgrade the judge from *uncalibrated* to *calibrated on a small sample* - on
  these 10 items the judge matched a human perfectly, so its verdicts here are not
  obviously mis-scoring.
- **Does not:** make the Track-2 recall "significant". n = 10, a single annotator (the
  gold-set author), same-family models. For a real agreement statistic, scale to a larger
  sample with a second independent annotator and report Cohen's kappa, not just raw
  agreement.

## Reproduce

```sh
CAL_N=10 uv run --extra live python -m evals.calibration   # worksheet -> bench/, then push human_found scores
```
