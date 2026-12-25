# MISSION-001 - Decisions

Each decision: the requirement, the choice, why it fits here, an alternative, and
when the alternative would win. Full ADR set in `docs/architecture.md` (AD1-AD14).

## D1 - ToT as a plain bounded loop, not a graph

- **Requirement:** branch/score/prune, possibly to depth, bounded.
- **Choice:** a pure `BoundedLoopOrchestrator` behind `OrchestratorPort` (AD1).
- **Why here:** no durability/HITL/streaming need; keeping it a readable core makes
  every gate unit-testable offline.
- **Alternative:** a LangGraph `StateGraph`. **Wins when** you need checkpointing,
  streaming, or human-in-the-loop resumption - none of which this task has.

## D2 - No equivalence gate; grounded-fact vs judged-score split

- **Requirement:** give the model real authority without pretending a risk score is
  ground truth.
- **Choice:** the cited span is a checkable fact; the score is an advisory judgement;
  a HumanReview is the decision of record (AD4). No deterministic verdict anchor.
- **Why here:** legal interpretation is not formalizable, so a "model == reference"
  gate (as in #5) would be dishonest.
- **Alternative:** an equivalence gate against a rules baseline (#5's design).
  **Wins when** the domain *is* formalizable (hard flags, legal floors) - credit, not
  clause interpretation.

## D3 - Grounding as a structural guarantee; bounded absence

- **Requirement:** no invented quotes; still be able to flag silence.
- **Choice:** exact-substring grounding in code; absence flag bounded to <=1,
  score-capped, only vs an expected-but-missing category (AD3).
- **Alternative:** let the model assert absences freely. **Wins never** for a
  screening tool - it reopens the hallucination hole. The cap is the price of keeping
  absence useful without it being unfalsifiable.

## D4 - Diversity by dedupe, not by self-labelling

- **Choice:** near-duplicate branches pruned in code (`domain/prune`); the
  `diversity_axis` and metric are secondary (AD6).
- **Why:** a self-labelled "axis" can be gamed; the dedupe is the real lever that
  lets ToT differ from a single pass.

## D5 - Two-home evaluation

- **Choice:** deterministic golden gate in CI (scripted model) + online model-quality
  lane (AD12). Track 1 is pass/fail; Track 2 is directional.
- **Alternative:** one online eval as the gate. **Loses** because it is flaky and
  cannot be a merge gate; and one offline eval cannot judge the un-formalizable thesis.

## D6 - Model choice by benchmark (AD14)

- **Requirement:** pick a model now that the Claude tiers are out of credit.
- **Choice:** parameterize Track-2 by tier, hard-gate the non-negotiables, soft-compare
  on cost-per-surfaced-reading; default to a non-Claude Azure tier.
- **Result:** `tier-standard-azure` won (highest tree recall at equal cost).
- **Alternative:** pick the "best" model by reputation. **Loses** - a smarter model
  can lose grounding, and the real metric is cost per successful task on *this* task.

## D7 - Langfuse via the non-Access ingestion host

- **Requirement:** generations visible in a dedicated #6 project.
- **Choice:** litellm success-callback to `langfuse-ingest.kanmegne.com` (key-authed,
  non-Access), not the Access-gated UI host; prompt identity off the reserved
  `metadata["prompt"]` key; `langfuse` pinned `>=4.7,<5`.
- **Alternative:** a Cloudflare Access bypass on the UI host. **Loses** - it fights the
  infra design, which already provides a dedicated ingestion host.
