# Stories - contract-clause-risk-explorer (#6)

- **BMAD role:** Scrum Master / PO (sharded backlog)
- **Project:** #6 · single-agent · Legal / Contracts · Tree of Thoughts
- **Date:** 2026-12-13 · **Status:** draft
- **Inputs:** [prd.md](prd.md) · [architecture.md](architecture.md) · [lld.md](lld.md) · **French version:** [stories.fr.md](stories.fr.md)

Grouped by epic (E0-E10). Each story's acceptance is implied by the AC wording, with a **Traces** link
to a PRD requirement or an ADR. `★` = **MVP-core** (PRD §4: a clause -> ranked, cited, non-binding risk
flags with the explored tree, or a cited abstention - deterministic, offline, scripted LLM, no keys).
There is **no equivalence gate** (AD4); the deterministic guarantees are structural.

## Epic overview
| Epic | Theme |
|------|-------|
| E0 | Foundations & CI |
| E1 | Domain: models + grounding + rubric + prune/diversity + abstain (pure) |
| E2 | ToT orchestrator (bounded loop) + scripted-LLM offline determinism |
| E3 | Structural gates: grounding + schema + bounds + abstention + injection |
| E4 | Fair single-pass baseline + comparative harness |
| E5 | LiteLLM `ExplorerLlmPort` (untrusted `<data>` boundary, temp 0, prompt identity) |
| E6 | CUAD fixture + bespoke gold set (+ CUAD -> R2) |
| E7 | Langfuse + FinOps + audit |
| E8 | Two-home evaluation |
| E9 | Streamlit UI + HumanReview |
| E10 | Depth>1 experiment (kept only if it beats fan-out) |

**MVP-core** (deterministic, offline, scripted LLM, no keys, CI-green; proves "zero ungrounded risk /
bounded absence / bounds / abstention / CUAD detection" on its own): S0.1, S0.2, S1.1-S1.8, S2.1, S2.2,
S2.3, S2.4, S3.1, S3.2, S3.3, S4.1, S6.1, S6.2, S8.1.
**MVP-live** (real LLM branch/score, untrusted boundary, observability, UI, online eval): S0.3, S4.2,
S5.1, S5.2, S5.3, S6.3, S6.4, S7.1, S7.2, S7.3, S8.2, S9.1.
**Experiment (post-MVP):** E10 (S10.1-S10.2), built only after MVP-core + MVP-live are green, solely to
produce the depth finding; it **never gates the MVP**. **CUAD -> R2 (S6.4) is built only on an explicit
go-ahead.** Epics **E7 (observability) and FinOps stay separate** from eval (distinct skills).

## E0 - Foundations & CI
- ★ **S0.1** Scaffold (uv, hexagonal `domain/application/infrastructure`, ruff + mypy --strict + pytest green). *Traces:* NFR11.
- ★ **S0.2** CI gate (ruff + mypy + pytest, offline/online split; a security check as in #1/#2). *Traces:* NFR11.
- **S0.3** Env settings (LiteLLM base/key, Langfuse, token cap, bounds `W`/`D`, model tier `tier-premium`; secrets in the vault; `.env.example`); no secrets committed. *Traces:* AD9, AD13.

## E1 - Domain (pure)
- ★ **S1.1** Contracts: `Clause`, `Span`, `CandidateReading`, `Branch`, `Risk`, `RiskReport`, `HumanReview` + enums (`RiskKind` span|absence, `Level` low|med|high, `Decision`); frozen, self-validating pydantic. *Traces:* §5.
- ★ **S1.2** **Grounding** (`domain/grounding.py`): `is_exact_substring(span, clause)` (offset-verified), span overlap; the per-branch groundability check. Pure, unit-tested. *Traces:* FR7, NFR2, AD3.
- ★ **S1.3** **Rubric** (`domain/rubric.py`): `level_to_int` (low/med/high -> 1/2/3), `score = product` (1-9), deterministic ordering. Pure. *Traces:* FR4, AD7.
- ★ **S1.4** **Prune + diversity enforcement** (`domain/prune.py`): drop dominated, **near-duplicate** (cited-span + reading overlap - the deterministic diversity guarantee), and ungrounded branches; Specification-style. *Traces:* FR5, AD6.
- ★ **S1.5** **Abstain** (`domain/abstain.py`): the **weakest-safe-bar** trigger (abstain iff no surviving risk cites any valid substring); empty / non-clause input -> abstain. Pure. *Traces:* FR8, NFR5, AD3.
- ★ **S1.6** **Diversity metric** (`domain/diversity.py`): a logged diversity measure over surviving branches (secondary to the dedupe guarantee). *Traces:* FR3, AD6.
- ★ **S1.7** **Absence-risk bound**: at most **1** per report, **score-capped** (never outranks a grounded span risk), labelled "absence/unverified", valid only when an **expected CUAD category has no matching span** (via S1.8). *Depends on* S1.8. *Traces:* AD3, NFR1.
- ★ **S1.8** **Category-presence detection** (`domain/categories.py`): the **41-category CUAD enum** + a pure check - does the clause instantiate category X (a grounded span maps to it)? This is the **checkable anchor** the absence-risk bound (S1.7) and Track-1 category matching (S8.1) rely on. *Traces:* AD3, §9.

## E2 - ToT orchestrator + scripted-LLM determinism
- ★ **S2.1** **Ports**: `ExplorerLlmPort` (`branch -> CandidateReading[]`, `score -> RatedReading`), `OrchestratorPort`, `ClockPort`, `TracePort`, `AuditPort`. *Traces:* §3 (hexagonal), AD1.
- ★ **S2.2** **`BoundedLoopOrchestrator`** (OrchestratorPort): branch -> score+ground -> prune -> rank/abstain, recursive to depth `D`, bounded by `W` x `D`. *Traces:* FR3-9, AD1.
- ★ **S2.3** **`ExploreClause`** use-case: receive -> validate groundable input -> orchestrate (via `OrchestratorPort`) -> rank/abstain -> `RiskReport` (+ audit). *Depends on* S2.2, S1.1-S1.8. *Traces:* FR1, FR9.
- ★ **S2.4** **Scripted `ExplorerLlmPort`** (fakes) so branch/score are deterministic offline. The scripted scenarios **cover every gate**: diverse branches, **near-duplicates** (dedupe), an **ungrounded** branch, an **all-ungroundable** clause (abstention), an **absence** risk, and an **injection** clause; the machinery terminates via each exit over fixed trees. *Traces:* AD8, S3.1-S3.3.

## E3 - Structural gates
- ★ **S3.1** **Grounding gate**: every `span` risk's cited spans are exact substrings (offset-verified); **ungrounded-risk = 0**; the absence-risk bound (S1.7) holds. *Traces:* NFR1, NFR2.
- ★ **S3.2** **Schema + bounds gate**: a valid typed `RiskReport` (or typed abstention); `len(branches) <= W`, depth `<= D`, tokens `<= budget`; exceeding -> fail-safe stop. *Traces:* NFR3, NFR4, AD9.
- ★ **S3.3** **Abstention + injection gate**: weakest-safe-bar abstention correct; a crafted **injection clause** cannot change behaviour, bounds, scores or the disclaimer (code-side, scripted). *Traces:* NFR5, NFR6, AD5.

## E4 - Fair single-pass baseline + comparative harness
- ★ **S4.1** **`SinglePassBaseline`**: a no-tree variant with the **same rubric + grounding**, prompted for the **single riskiest reading** (a strong best-effort, not a strawman). *Traces:* FR10, AD4.
- **S4.2** **Comparative harness**: run ToT + baseline on the same clause; the delta is measurable (structural parity offline; recall-of-riskier-reading online). *Traces:* NFR7.

## E5 - LiteLLM ExplorerLlmPort (live)
- **S5.1** **`LiteLLMExplorer`** (branch + score, temp 0, injectable `complete`); parses model output into `CandidateReading[]` / `RatedReading`; errors fail safe. *Traces:* AD13.
- **S5.2** **Untrusted-clause `<data>` boundary**: the clause reaches the model **only inside the boundary**, never as instructions; an injection cannot change behaviour, bounds or disclaimer (live test). *Traces:* AD5, NFR6.
- **S5.3** **Prompt registry**: the branch / score system prompts carry name/version/hash; the identity is on every generation's metadata. *Traces:* AD10.

## E6 - CUAD fixture + bespoke gold set
- ★ **S6.1** **CUAD acquisition + fixture**: a **one-off** download of CUAD (CC BY 4.0, HuggingFace / Atticus), parse its SQuAD-style JSON (clause text + category + char span), then select and commit a subset of **~20-30 labelled clauses** across ~8-10 high-risk categories; a loader. *Traces:* §9 (Track 1), AD11.
- ★ **S6.2** **41-category CUAD enum (domain) + constrained category mapping**: the enum lives in `domain/categories.py` (S1.8); the **constrained generation** to it is in the **LiteLLM adapter** (E5), `other` otherwise; only enum categories scored in Track 1. *Traces:* §9, AD11.
- **S6.3** **Bespoke ambiguous-clause gold set** (**>= ~30-50** clauses). **Source the clause text externally** (CUAD / real contracts) and author **only** the alternative riskier reading + a stated criterion for "riskier" - **do not self-author both input and answer** (the eval would be circular). **Bias noted:** the finding is **directional**, and the riskier-reading labels should be independently sanity-checked. Carries the ToT thesis. *Traces:* §9 (Track 2), NFR7.
- **S6.4** **CUAD full set -> R2** (`contract-clause-risk-explorer/`, CC BY 4.0 attributed); runtime/CI need only the committed fixture. **Gated: built only on an explicit go-ahead.** *Traces:* AD11.

## E7 - Langfuse + FinOps + audit
- **S7.1** **Langfuse: a dedicated #6 project**; the `TracePort` emits **spans only** (branch / score / prune), **no generations** (the gateway owns generations so each LLM call is logged **once**); eval runs not traced; no-op default. *Traces:* AD10, NFR10.
- **S7.2** **Audit store**: `record(RiskReport)` + `record_review(HumanReview)` bound to `report_id`, **fail-closed** (no report returned without its record). Note: clause text may be sensitive; CUAD is public, real use redacts (Presidio). *Traces:* §8.
- **S7.3** **FinOps**: branches x depth x tokens per run; **ToT vs baseline** cost delta; `bench/` doc; LiteLLM `max_budget` hard cap. *Traces:* NFR8, AD9.

## E8 - Two-home evaluation
- ★ **S8.1** **Track-1 golden gate** (CI, scripted model + CUAD fixture): ungrounded-risk = 0; grounding = 100%; valid schema; bounds; correct abstention; an **injection golden case**; and **CUAD Recall@3** (a surfaced risk hits an expert category iff cited-span overlap **>= 50%** and category matches). *Depends on* S6.1, S6.2, S1.8. *Traces:* NFR1-6, §9.
- **S8.2** **Track-2 online** (model-quality, Langfuse): **ToT vs the fair baseline** on the bespoke gold set - recall of the riskier reading, faithfulness to the cited span, inter-run consistency, branch diversity; human + LLM-judge. **Directional at this scale** (the #2 lesson). *Depends on* S6.3, S5.1, S4.1. *Traces:* NFR7, §9.

## E9 - Streamlit UI + HumanReview
- **S9.1** **Streamlit**: paste a clause -> the **explored tree** + the top cited risks + the **"not legal advice" non-binding disclaimer**; captures the mandatory **`HumanReview`** (accept_flags / dismiss / escalate), persisted to the audit store. *Traces:* FR11, §8.

## E10 - Depth>1 experiment (post-MVP)
- **S10.1** **Depth>1 in the same bounded recursive loop**: expand a surviving reading into sub-readings, bounded by `D`; no framework change. *Traces:* AD2.
- **S10.2** **Measure depth>1 vs fan-out** on the bespoke gold set (recall of riskier reading + FinOps); **kept only if it beats fan-out**. Honest finding either way. *Traces:* AD2, NFR7, NFR8.

## Reuse from #2/#3/#4/#5 (copy-now, extract-at-third-consumer)
The LiteLLM adapter pattern, the Langfuse no-op tracer + one-call-once discipline, `ClockPort`, the
untrusted-`<data>` boundary, the prompt registry, the scripted-port offline-eval harness, and the
two-home eval shape are reused by copying now; a shared library is extracted only at the third consumer
(rule of three).

## Next
Create the repo `contract-clause-risk-explorer` (with a description), build the **MVP-core** to a green
offline gate (deterministic, scripted LLM, no keys), then **MVP-live** (LiteLLM branch/score + untrusted
boundary + observability + UI + online eval), then the **depth>1 experiment** (E10). Same per-project
deliverables as #1-#5: bilingual blog + proof captures + README system-design diagram + a gitignored
LinkedIn post, plus the `docs/learning/` knowledge-transfer parity. LLD: [lld.md](lld.md).
