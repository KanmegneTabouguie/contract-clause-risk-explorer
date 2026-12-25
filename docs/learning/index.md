# Learning index - contract-clause-risk-explorer (#6)

Knowledge transfer for this project: how it works, why it was built this way, and
how to reproduce and extend it without an AI agent. Tied to the real code in
`src/contract_clause_risk_explorer/` and `evals/`.

## Concepts (write-once, reused)

- [Tree of Thoughts](concepts/tree-of-thoughts.md) - branch / score / prune as a bounded search, and why it is a plain loop here, not a graph.
- [Grounding and abstention](concepts/grounding-and-abstention.md) - why a cited span must be an exact substring, the bounded absence flag, and the weakest safe bar.
- [Two-home evaluation and model selection](concepts/two-home-eval-and-model-selection.md) - a deterministic CI gate vs an online model-quality lane, and choosing a model by benchmark not reputation.

## Missions

- [MISSION-001](missions/MISSION-001/mission.md) - build the deterministic ToT clause risk explorer, add the live path, and run the two-home evaluation.
  - [Decisions](missions/MISSION-001/decisions.md) · [Tutorial](missions/MISSION-001/tutorial.md) · [Exercises](missions/MISSION-001/exercises.md)

## Progress

See [progress.md](progress.md).

## Reading order

1. The three concept notes (they explain the vocabulary the code uses).
2. MISSION-001 mission + decisions (what was built and why).
3. The tutorial (reproduce it from a clean checkout) and the exercises (prove you can extend it).
