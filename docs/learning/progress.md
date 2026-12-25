# Progress - contract-clause-risk-explorer (#6)

Level changes only on evidence (a passed exercise or an independent assessment).

| Skill | Level | Evidence |
|-------|-------|----------|
| Tree-of-Thoughts orchestration (bounded, hexagonal) | Implemented | `application/orchestrator.py`; 43 offline tests green |
| Grounding + bounded absence + abstention | Implemented | `domain/grounding,abstain,categories`; golden gate ungrounded = 0 |
| Two-home evaluation | Implemented | `evals/golden.py` (CI gate) + `evals/track2.py` (online) |
| Model selection by benchmark | Implemented | `evals/track2.py` parameterized; `bench/TRACK2.md` |
| Depth>1 vs fan-out experiment (E10) | Implemented | `evals/depth.py`; `bench/DEPTH.md` |
| Observability (Langfuse, one-call-once) | Implemented | `infrastructure/observability.py`; traces verified in the #6 project |

**Not yet proven (needs an independent assessment):** the human reproducing the
golden gate and adding a CUAD screen unaided (see `missions/MISSION-001/exercises.md`),
on a different target, days later. Mastery is proven by that, not asserted here.

## Next practice

Do the three exercises; then take the Autonomie assessment: build a one-category
clause screener for a *different* clause type (e.g. data-processing addenda) with the
same grounding + abstention guarantees, no solution provided.
