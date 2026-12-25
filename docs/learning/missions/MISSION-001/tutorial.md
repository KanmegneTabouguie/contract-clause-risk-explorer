# MISSION-001 - Reproduction tutorial

Reproduce the project from a clean checkout, no AI agent needed.

## Prerequisites

- Python 3.11+ and [uv](https://docs.astral.sh/uv/).
- For the live path only: a LiteLLM-compatible gateway URL + key, set in `.env`
  (copy `.env.example`). Offline work needs no keys.

## 1. Clone and run the offline gate

```sh
git clone https://github.com/KanmegneTabouguie/contract-clause-risk-explorer
cd contract-clause-risk-explorer
uv run pytest -q          # expect: all tests pass
uv run ruff check .
uv run mypy src tests evals
```

Expected: the whole deterministic machinery (branch/score/prune/abstain, grounding,
bounds, injection-safety) passes with no network and no keys.

## 2. Run the Track-1 golden gate and read the numbers

```sh
uv run python -m evals.golden
```

Expected JSON: `structural.ungrounded_span_risks = 0`, `all_grounded = true`,
`within_bounds = true`, `abstains_when_ungroundable = true`, `injection_score = 4`
(not 9), and `cuad.recall = 0.8` (24/33). The recall floor is in `evals/golden.py`
(`RECALL_FLOOR`).

## 3. Explore a clause locally (offline rule screen)

```sh
uv run python -m contract_clause_risk_explorer "Either party may terminate at any time. Vendor shall maintain insurance."
```

Expected: a JSON `RiskReport` with grounded risks (Termination for Convenience,
Insurance), each cited; or an abstention for a clause with no screen match.

## 4. The UI

```sh
uv run --extra ui streamlit run review.py
```

Paste a clause, read the ranked cited risks and the explored branches, record a
`HumanReview`, download the report.

## 5. The live path and the two online evals (optional, needs a gateway)

```sh
cp .env.example .env        # fill LITELLM_BASE_URL + LITELLM_API_KEY
# model string is openai/<tier> for an OpenAI-compatible gateway
uv run --extra live python -m contract_clause_risk_explorer --model openai/tier-standard-azure "Either party may terminate this Agreement without cause upon thirty days notice."

# Track 2: tree vs baseline across tiers (quality-vs-cost table)
TRACK2_TIERS="openai/tier-standard-azure,openai/tier-premium-azure" \
TRACK2_JUDGE="openai/tier-premium-azure" \
uv run --extra live python -m evals.track2

# E10: depth>1 vs fan-out
DEPTH_MODEL="openai/tier-standard-azure" DEPTH_JUDGE="openai/tier-premium-azure" \
uv run --extra live python -m evals.depth
```

For Langfuse tracing, set `LANGFUSE_ENABLED=true` and point `LANGFUSE_HOST` at the
**non-Access ingestion host** (key-authed), not the Access-gated UI host.

## Expected outputs

- Track 2: a markdown table of tree recall / baseline recall / lift / tokens per tier.
- Depth: a table of recall and tokens for fan-out vs depth, plus a verdict line.

## Common mistakes

- Using the UI host for `LANGFUSE_HOST` -> traces silently dropped by Cloudflare
  Access (use the ingestion host).
- Omitting the `openai/` prefix on the model -> litellm "Provider List" error.
- Putting the prompt identity under `metadata["prompt"]` -> litellm rejects it
  (reserved key); use another key.

## Recovery

Everything offline is idempotent and keyless. If the live path errors, the use-case
fails safe to an abstention; re-run after fixing credentials. No persistent state to
reset (the audit store is in-memory).
