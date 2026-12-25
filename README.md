# Contract Clause Risk Explorer

Project #6 of the roadmap. Paste one contract clause; get **ranked, cited,
non-binding risk flags** with the explored tree, or a **cited abstention** when
nothing grounds. A Tree-of-Thoughts loop proposes several readings, rates each,
checks every quote against the submitted text, and prunes near-duplicates. Scores
are advisory estimates for a human reviewer; this is not legal advice.

## Design in one line

Hexagonal: the core (grounding, rubric, prune, abstain, categories) knows nothing
of the model. A `BoundedLoopOrchestrator` runs `branch -> score + ground -> prune`
within a width bound; the clause reaches a model only as untrusted data. The
guarantees are **structural**, not a trusted verdict:

- a `span` risk must cite **exact substrings** of the clause (offset-verified);
- an `absence` risk is **bounded** (at most one, score-capped, only against an
  expected-but-missing category) so it never outranks verified text;
- **abstain** when no reading cites a valid substring (weakest safe bar);
- near-duplicate readings are **pruned in code** (diversity by dedupe);
- an injected instruction inside a clause is data, never control.

## Run it

```sh
uv run python -m contract_clause_risk_explorer "The agreement renews automatically unless either party gives notice."
cat clause.txt | uv run python -m contract_clause_risk_explorer
```

Local mode uses offline keyword screens for ten high-risk CUAD categories
(Non-Compete, Exclusivity, Anti-Assignment, Termination for Convenience,
Liquidated Damages, Cap on / Uncapped Liability, Audit Rights, Insurance, Minimum
Commitment). A clause with no match yields an abstention.

The review UI:

```sh
uv run --extra ui streamlit run review.py
```

For model-generated interpretations, install the `live` extra and configure a
LiteLLM provider. Each run proposes up to three readings and rates each; every
quote is verified against the original clause before ranking.

```sh
uv run --extra live python -m contract_clause_risk_explorer --model openai/gpt-4o-mini "Either party may terminate without prior notice."
```

## Evaluation (two homes)

- **Track 1 - golden gate (CI, deterministic, offline, no keys):** hard
  structural invariants (ungrounded-risk = 0, grounding = 100%, valid schema,
  width bound, correct abstention, injection-safe) plus a measured **CUAD
  Recall@3** over a committed fixture of real labelled clauses. Current recall
  **0.80** (24/30); the misses are paraphrased or counterintuitively-labelled
  clauses a keyword screen cannot catch - the honest motivation for the model path.
- **Track 2 - online:** tree vs the fair single-pass baseline on a bespoke gold
  set of 33 ambiguous clauses (CUAD text, authored riskier readings), judged by an
  LLM. The harness is **parameterized by model tier** and emits a quality-vs-cost
  table across candidates (`tier-standard-azure` / `tier-premium-azure` /
  `tier-opensource` - never a Claude tier, those are out of credit), so the model
  choice is a reproducible artifact. Directional at this scale.

```sh
uv run --extra live python -m evals.track2   # needs LITELLM_API_KEY + LITELLM_BASE_URL
```

## Measured results (proof)

![The app: two grounded, cited risks for a termination-plus-exclusivity clause, with character offsets, the non-binding disclaimer, and the mandatory human-review form](proof/streamlit.png)

- **Track 1** (`proof/golden.txt`): ungrounded-risk 0, grounding 100%, bounds,
  abstention, injection-safe; **CUAD Recall@3 = 0.80**.
- **Track 2** ([`bench/TRACK2.md`](bench/TRACK2.md)): ToT beats the fair baseline,
  more on the weaker model (`tier-standard-azure` 0.909 vs 0.788, **+0.121**;
  premium 0.879 vs 0.848, +0.031); the cheaper tier wins the model-selection call.
- **Depth&gt;1** ([`bench/DEPTH.md`](bench/DEPTH.md)): an honest negative result -
  fan-out (0.939) beats depth (0.788) at ~half the tokens, so depth&gt;1 is kept as an
  opt-in capability, not the default.
- **FinOps** ([`bench/FINOPS.md`](bench/FINOPS.md)): the tree costs ~2.2x the
  baseline's tokens.

Write-up: [blog/post.md](blog/post.md) (EN) · [blog/post.fr.md](blog/post.fr.md) (FR).
Learning docs: [docs/learning/index.md](docs/learning/index.md).

## Evaluation harness

Bespoke and in-repo (not promptfoo / deepeval / OpenAI-evals): **one harness, two
lanes**, via ports + injectable adapters. The eval targets `ExplorerLlmPort`, so a
**scripted explorer** (fixed branch/score, no network) drives the deterministic lane and
the **LiteLLM explorer** drives the online lane; the live adapter takes an **injectable
completion** (canned JSON in tests, the gateway in real runs) and an **injectable LLM
judge** (stubbed offline); a token-counting wrapper gives cost and a fixed clock makes
reports reproducible.

- **Deterministic lane** (hard CI gate, no keys): `uv run pytest` + `evals/golden.py`.
- **Online lane** (directional): `uv run --extra live python -m evals.track2` and
  `evals.depth`; their logic is still unit-tested offline with stubs.

The soft lane also produces a **shareable report artifact**: `evals/experiment.py` pushes
the gold set as a **Langfuse Dataset** and logs the Tree-of-Thoughts run as a **Langfuse
Experiment** (per-item traces + an LLM-judge score + run-vs-run comparison in the
dashboard) - this is the hybrid in practice: bespoke for the gate, the tool for the
comparison and the report.

```sh
uv run --extra live python -m evals.experiment   # needs gateway + Langfuse keys
```

(For a quick prompt/model matrix without the pipeline, an off-the-shelf tool like
promptfoo is the alternative; here the Experiment is preferred because it runs the real
pipeline.)

Custom because the structural guarantees (no invented quote, injection cannot change a
score) are code-level invariants a generic eval tool cannot assert - and the harness is
itself the artifact. Langfuse supplies the generation traces for online runs.

## Checks

```sh
uv run pytest -q
uv run ruff check .
uv run mypy src tests evals
uv run python -m evals.golden   # print the Track-1 metrics
```

## Data

`src/contract_clause_risk_explorer/data/cuad_fixture.json` is a small subset of
[CUAD](https://github.com/TheAtticusProject/cuad) (The Atticus Project, CC BY
4.0): real labelled clause excerpts used by the offline detection gate. The full
dataset is not committed.
