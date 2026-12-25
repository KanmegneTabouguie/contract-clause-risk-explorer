# MISSION-001 - Build the Tree-of-Thoughts clause risk explorer

- **Mode:** Autonome with knowledge transfer.
- **Objective:** From one contract clause, produce ranked, cited, non-binding risk
  flags with the explored tree, or a cited abstention - deterministic and offline
  by default, with an opt-in live model path and a two-home evaluation.
- **Business/operational value:** a screening aid that a human reviewer can trust
  *because* every flag is traceable to exact clause text, and that refuses to guess.

## Architecture touched

Hexagonal, in `src/contract_clause_risk_explorer/`:

- `domain/` - pure: `models` (frozen value objects, `RiskKind span|absence`),
  `grounding`, `rubric`, `prune`, `abstain`, `diversity`, `categories` (41-label
  CUAD enum + screens).
- `application/` - `ports` (ExplorerLlmPort/Orchestrator/Clock/Trace/Audit),
  `orchestrator` (BoundedLoopOrchestrator), `explore` (ExploreClause use-case),
  `baseline` (fair single-pass).
- `infrastructure/` - `scripted` (offline gate fakes), `local` (CUAD rule screen),
  `live` (LiteLLM, untrusted-data boundary), `audit`, `clock`, `trace`,
  `langfuse_trace`, `observability`, `finops`, `fixtures`, `settings`.
- `evals/` - `golden` (Track 1), `track2` (Track 2), `comparative`, `depth` (E10).

## Concepts involved

[Tree of Thoughts](../../concepts/tree-of-thoughts.md) ·
[Grounding and abstention](../../concepts/grounding-and-abstention.md) ·
[Two-home evaluation and model selection](../../concepts/two-home-eval-and-model-selection.md).

## Acceptance (met)

- Offline gate green: `pytest` (43 tests), `ruff`, `mypy --strict`.
- Track-1 golden gate: ungrounded = 0, grounding 100%, bounds, abstention,
  injection-safe, CUAD Recall@3 = 0.80.
- Live path reaches the gateway (Azure tier); Track-2 produced a real
  quality-vs-cost table (`bench/TRACK2.md`).
- Observability: generations logged to the self-hosted Langfuse project via the
  ingestion host.

## Evidence

- `bench/TRACK2.md` (ToT vs baseline across tiers), `bench/FINOPS.md`,
  `bench/DEPTH.md` (E10 finding).
- CI: `.github/workflows/ci.yml` offline gate green on each push.

## Operational risks and how they are contained

Prompt injection (untrusted-data boundary + code rails), fabricated risk (grounding
gate, ungrounded = 0), runaway search (W x D x token bounds), automation bias
(non-binding disclaimer + mandatory HumanReview). See `decisions.md`.

## What the human should be able to do after this

Explain why a cited span is trustworthy but a score is not; reproduce the golden
gate; add a new CUAD screen; and run the model-selection benchmark to justify a
model choice. See `exercises.md`.
