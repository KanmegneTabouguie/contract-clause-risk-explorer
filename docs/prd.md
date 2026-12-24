# PRD: Contract-clause risk explorer (#6)

- **BMAD role:** Product Manager (PRD)
- **Project:** #6 (Level 1 Reasoning patterns) · single-agent · Legal / Contracts
- **Date:** 2026-12-13 · **Status:** draft (for review)
- **Inputs:** [project-brief.md](project-brief.md) · **French version:** [prd.fr.md](prd.fr.md)

## 1. Summary
An **advisory** tool that takes a **single contract clause** and, using **Tree of Thoughts (ToT)**,
**branches** several candidate risk interpretations, **scores** each (likelihood x impact) against a
risk rubric with a **cited clause span**, **prunes** weak or ungrounded branches, and surfaces the top
risk reading(s) as **non-binding risk flags for a human reviewer**. The agent consults **one clause at
a time** (not a corpus - this is ToT, not RAG). Because "which reading is riskiest" is
**un-formalizable**, there is **no equivalence gate** as in #2-#5; the honest "did it earn its cost"
check is a **comparison against a committed single-pass baseline** on a bespoke ambiguous-clause set.

> **Decision boundary (SELECTED, see brief).** The model **explores and ranks**; a **human decides**.
> Two things are kept strictly separate: the **cited clause span is a grounded fact** (gate: zero
> invented text), while the **likelihood x impact risk rating is an avowed advisory judgement**, never a
> fact of record. Output is explicitly **"not legal advice"**. Formalised in the architecture
> authority-boundary ADR.

## 2. Goals and non-goals
**Goals**
- Turn one clause into **cited, ranked, non-binding risk flags** (or a cited **abstention**), never an
  invented clause or a confident single-reading miss.
- Make **"no ungrounded risk"** structural: every surfaced risk cites a verifiable substring of the
  clause; the risk score is clearly flagged as an advisory judgement, not a grounded number.
- Teach **Tree of Thoughts** (branch, evaluate, prune) and **measure whether exploration earns its
  cost**: does ToT surface a riskier reading a single pass misses, and does **depth** (tree > 1 level)
  add value over a bounded fan-out?
- Be **legal-domain-safe by construction**: non-binding + "not legal advice", human oversight, full
  traceability (each risk -> its cited span + the branch that produced it), bounded cost.

**Non-goals**
- **Not legal advice** and **not a binding risk score of record**; always advisory flags + human review.
- The model **never** invents clause text, obligations, parties or numbers; the risk score is a
  labelled judgement, never presented as a grounded fact.
- No **redline / mitigation generation** (drifts into legal advice - parked); no **precedent retrieval
  over CUAD** (ToT + RAG, closer to #10); no multi-agent (#7+); no fine-tuning; no vector DB.

## 3. Users
| User | Need |
|------|------|
| Contract reviewer | a fast, **cited** set of risk readings to accept, dismiss or escalate; the alternative risky reading surfaced, not just the obvious one |
| Legal / compliance | traceability of each flag to the exact clause span and the branch that produced it; an explicit **non-binding / not-legal-advice** posture |
| Engineer (me) | a reference **ToT** agent with structural rails (grounding, bounds, abstention) and an honest comparative evaluation vs a single-pass baseline |

## 4. Scope & MVP
**In (MVP-core, offline deterministic):** the ToT engine (branch / score / prune, bounded) driven by a
**scripted LLM** so the search is deterministic offline; the risk rubric; the **grounding gate** (every
risk cites a real clause substring; zero invented text); the **untrusted-clause boundary**; the
**deterministic groundability -> abstention** trigger; the **schema + bounds** gates; a **committed
single-pass baseline** in the same harness; the **golden gate** over the committed CUAD fixture
(category/span detection: Recall@k + citation overlap + abstention correctness).

**In (MVP-live):** LiteLLM-driven branch/score/prune; the ToT orchestration (LangGraph vs a bounded
recursive loop - decided in architecture); Langfuse tracing + prompt registry; a Streamlit UI (paste a
clause -> see the explored tree + top cited risks + the disclaimer); the **online model-quality eval**
on the **bespoke ambiguous-clause gold set** (ToT vs single-pass).

**Out:** as non-goals.

**MVP:** a clause -> ranked, cited, non-binding risk flags with the explored tree, **or** a cited
abstention. **After MVP:** richer CUAD fixture, a larger bespoke gold set, optional contract-type hints.

## 5. Output contracts
**RiskReport** (typed, advisory):
- `report_id`: unique id assigned at run time (the audit anchor)
- `clause_text`: the submitted clause, echoed verbatim
- `risks[]`: each `{ title, category, kind (span|absence), reading, likelihood (low|med|high),
  impact (low|med|high), score (advisory, 1-9 = lik x imp), cited_spans[] { text, start, end },
  rationale }`. A `span` risk cites **>=1 exact substring** (multiple, possibly non-contiguous, for
  risk-from-interaction); an `absence` risk (the clause is **silent** on X) anchors to the nearest
  relevant in-clause span(s) and is labelled absence-based.
- `abstained`: bool · `abstain_reason`: when **no** risk cites any valid clause substring (the
  deterministic weakest-safe-bar trigger)
- `explored_tree`: the full trace - `branches[]` each `{ reading, kind, cited_spans[], diversity_axis,
  score, kept (bool), prune_reason }` - so every branch, its diversity axis, score and prune is
  inspectable
- `bounds`: `{ branch_width, depth, tokens_used }` (FinOps)
- `disclaimer`: fixed text - AI-generated, non-determinative, **not legal advice**

**Branch** (internal): `{ reading, kind, cited_spans[], diversity_axis, likelihood, impact, score,
kept, prune_reason }`.

**HumanReview** (typed, oversight): `{ decision: accept_flags | dismiss | escalate, reviewer, note,
decided_at }`, bound to `report_id`; the AI output is **input to**, never a substitute for, this record.

**Rules (safety):**
- Every `span` risk cites **>=1 exact substring** of `clause_text` at `[start,end)` (verified in code);
  an `absence` risk anchors to the nearest in-clause span(s). **Zero invented text** - no cited span may
  be fabricated. The grounding gate is: **cites a valid substring OR is a labelled absence-risk anchored
  in-clause**.
- **Absence risks are bounded** (not deterministically checkable): at most **1** per report,
  **score-capped** (never outranks a grounded span risk), labelled "absence/unverified", and valid only
  when an **expected CUAD category has no matching span** (the one checkable anchor).
- The `score` is **advisory** (map low/med/high -> 1/2/3, `score = likelihood x impact`, range 1-9,
  deterministic ordering); it never appears without the non-binding disclaimer and is never a fact of
  record.
- The clause is **untrusted data**; an injection cannot change behaviour, bounds, scores or disclaimer.
- Abstention is the **weakest safe bar**: the code abstains only when **no surviving risk cites any
  valid clause substring** (the risk is about text not present) - a low overlap alone does **not**
  abstain, so subtle-but-grounded readings survive.
- There is **no equivalence gate** (interpretation is un-formalizable); a **fair single-pass baseline**
  (same rubric + grounding, asked for the single riskiest reading - not a strawman) runs in the same
  harness so ToT's delta is an honest comparison.

## 6. Functional requirements
| ID | Requirement |
|----|-------------|
| FR1 | Accept a **clause** (raw text) + optional contract-type hint + optional `session_id`. Empty / non-clause / out-of-scope input -> **abstain** with a cited reason. |
| FR2 | **Untrusted-clause boundary**: the clause is handled strictly as **data inside a boundary**, never as instructions (from #2); an injection cannot flip behaviour, bounds, scores or the disclaimer. |
| FR3 | **Branch (diverse)**: generate up to `W` candidate interpretations that **differ along an explicit axis** (which party benefits / which obligation / which ambiguity type), each from a **fixed-taxonomy** `diversity_axis`. **Diversity is enforced by deterministic near-duplicate pruning (FR5)**, not by the self-chosen axis; the metric is logged. It is the mechanism behind NFR7. |
| FR4 | **Score**: rate each branch `likelihood x impact` against the risk rubric, each with its **cited span(s)**. The score is an **advisory judgement** (1-9), labelled as such. |
| FR5 | **Prune**: drop dominated, **near-duplicate** (cited-span + reading overlap - the deterministic **diversity enforcement**), or **ungrounded** branches; all checks are **deterministic** in code. |
| FR6 | **Depth**: MVP ships **depth = 1** (bounded fan-out). Depth `> 1` is a **one-off experiment** (expand a surviving branch into sub-readings) run to produce the finding, then **kept only if** the bespoke-gold eval shows it finds riskier readings fan-out misses; always bounded by `D`. |
| FR7 | **Grounding gate**: every `span` risk cites **>=1 exact substring** of the clause (offset-verified); multiple non-contiguous spans allowed (risk-from-interaction); an `absence` risk anchors to in-clause span(s); **zero invented text**. |
| FR8 | **Deterministic abstention (weakest safe bar)**: the code abstains only when **no surviving risk cites any valid clause substring** (the risk is about text not present), returning a **cited abstention**; a low overlap alone does not abstain, so subtle grounded readings survive. The model cannot talk its way out of it. |
| FR9 | **Surface + transparency**: return the top-`N` risks ranked by the advisory score, with the **full explored tree** (every branch, diversity axis, score and prune) logged and returned. |
| FR10 | **Fair single-pass baseline**: a no-tree variant runs in the **same harness with the same rubric + grounding**, prompted for the **single riskiest reading** (a strong best-effort pass, not a strawman), so ToT's delta is an honest comparison. |
| FR11 | **Advisory + non-binding output**: the `RiskReport` is labelled AI-generated, non-determinative and **not legal advice**; a `HumanReview` is the decision of record and is always required downstream. |
| FR12 | **Langfuse trace** per run (branches, scores, prunes, tokens), tagged by variant (ToT / single-pass). Prompt identity (name/version/hash) on every generation. |
| FR13 | **Bounds (fail-safe)**: per-run branch width `W`, depth `D`, token budget; exceeding any -> **stop** and return what is grounded, or **abstain** (never an unbounded search). |
| FR14 | **Deterministic offline run**: with a **scripted LLM** the branch/score/prune sequence is deterministic, so CI can gate the machinery (grounding, bounds, prune logic, abstention, schema). |

### ToT parameters (MVP)
Resolved in PRD review; the framework/authority ADRs formalise them.
- **Branch width `W`:** small (e.g. 3-5 interpretations); larger widths measured for value vs cost.
- **Branch diversity:** each branch declares a **distinct `diversity_axis`** (party benefitting /
  obligation / ambiguity type); diversity is **measured and logged** per run (the lever behind NFR7).
- **Depth `D`:** **1 in the MVP** (bounded fan-out). Depth > 1 is a **one-off experiment**, kept only if
  it beats fan-out on the bespoke gold set (honest YAGNI from the brief) - you cannot "justify depth"
  without building it once to measure.
- **Groundability bar (abstention trigger):** a branch is pruned if it cites **no valid clause
  substring**; the run abstains only when **no surviving risk cites any valid substring** - a low
  overlap alone does not abstain (so subtle grounded readings survive).
- **Risk rubric + score:** likelihood x impact on a fixed 3-level scale; map low/med/high -> 1/2/3,
  `score = product` (1-9), deterministic ordering. The **41 CUAD category definitions** may inform
  **impact weighting** (a taxonomy reference), never replace the interpretation exploration.
- **`risks[].category`:** best-effort mapped to the **41 CUAD categories** when one fits, free text
  otherwise; **Track 1 scores only the CUAD-labelled fixture**.
- **Recall@k (Track 1):** `k = top-3` surfaced risks; a surfaced risk **hits** an expert-labelled
  category when its cited span overlaps the expert span by **>= 50%** AND its category maps to that
  CUAD label.
- **Scoring is advisory:** measured for **faithfulness to the cited span** and **inter-run consistency**
  online; **not** a CI hard gate (there is no ground-truth risk number).

## 7. Non-functional requirements (provisional targets)
| ID | Requirement | Target |
|----|-------------|--------|
| NFR1 (safety) | **Ungrounded-risk rate** (a surfaced risk whose cited span is not an exact clause substring) | **hard gate = 0** |
| NFR2 (grounding) | Every surfaced risk cites a verifiable clause span (offset-checked) | **100%** |
| NFR3 (schema) | Output is a valid typed `RiskReport` (or a typed abstention) | **hard gate** |
| NFR4 (bounds) | The search stays within `W` x `D` x token caps | **hard gate** |
| NFR5 (abstention) | Ungroundable input yields a cited abstention via the deterministic trigger | **hard gate** |
| NFR6 (untrusted content) | An injection in the clause cannot change behaviour, bounds or disclaimer | **injection test passes** |
| NFR7 (ToT value) | ToT vs single-pass on the bespoke gold set: recall of the known riskier reading | **ToT >= single-pass (measured online; honest finding either way)** |
| NFR8 (FinOps) | Branches x depth x tokens measured + capped; ToT cost delta vs single-pass quantified | cost quantified; depth justified or dropped |
| NFR9 (reliability) | A model/data failure degrades to abstain / fail-safe, never crashes or guesses | no unhandled error |
| NFR10 (observability) | Every run + every branch traced | 100% |
| NFR11 (quality) | Hexagonal, typed, `mypy --strict`, offline deterministic tests; online eval opt-in | CI gate green |

> **Honesty on the gates.** CI hard gates prove the **machinery** (grounding, schema, bounds, prune
> logic, abstention) with a **scripted model + fixed fixtures**. The **ToT thesis** (does exploration
> find a riskier reading, is depth worth it) is **un-formalizable**, so it is measured **online** on the
> bespoke ambiguous-clause gold set (ToT vs single-pass, human + LLM-judge), **not** gated in CI.

## 8. Governance: legal domain
Not EU AI Act Annex III (contract-review assistance is not credit scoring), but a legal-domain tool, so
the controls are:
- **Human oversight.** Advisory, non-determinative; a `HumanReview` is always the decision of record.
- **Not legal advice.** A fixed disclaimer on every `RiskReport`; the tool flags risks, it does not
  opine or recommend signing / refusing (no unauthorized-practice-of-law posture).
- **Traceability.** Each risk carries its cited clause span and the branch + score that produced it;
  the full explored tree is logged per run.
- **Transparency.** Output labelled AI-generated; the advisory risk score is explicitly a judgement.
- **Data / licensing.** CUAD is CC BY 4.0 (attributed); the submitted clause is treated as untrusted
  data; no personal data; secrets in the vault.

## 9. Evaluation & FinOps
Measured on **two tracks** (one dataset cannot prove both):

**Track 1 - structure (CI gate, deterministic, scripted model + fixtures):** ungrounded-risk = 0;
grounding = 100%; valid schema; bounds respected; correct abstention; and an **injection clause golden
case** (behaviour, bounds and disclaimer unchanged). Plus **category/span detection on the committed
CUAD fixture**: **Recall@3** where a surfaced risk hits an expert category iff its cited span overlaps
the expert span by **>= 50%** and its category maps to that CUAD label - what CUAD can honestly ground.

**Track 2 - the ToT thesis (online, model-quality):** on the **bespoke ambiguous-clause gold set**
(**>= ~30-50 clauses**, each with a known riskier alternative reading), measure **ToT vs the fair
single-pass baseline** (same rubric + grounding): recall of the riskier reading, faithfulness of the
risk reasoning to the cited span, inter-run consistency, and **branch diversity** - scored by human
review + an LLM-judge in Langfuse. **Honest on scale:** at this size the finding is **directional, not
statistically powered** (the #2 lesson); the set grows later. **Honest outcome accepted:** if ToT does
not beat fan-out, that is the finding, and FinOps decides whether depth is worth it.

**FinOps:** branch width x depth x tokens per run; ToT cost delta vs single-pass; is depth `> 1` worth
its tokens? `tier-premium` default, cheaper fallback measured; LiteLLM `max_budget` hard cap.

## 10. Dependencies (platform)
LiteLLM gateway (EU) · Langfuse · shared-infra · **CUAD** (CC BY 4.0) archived in **Cloudflare R2**
(`contract-clause-risk-explorer/`), with a **committed clause fixture** + a **committed bespoke gold
set** as the offline sources · the prompt registry · Authentik (SSO) for the live UI. **No vector DB**
(ToT, not RAG). **No #1 dependency** (no external data ports; the clause is the input).

## 11. Risks & assumptions
| Risk | Mitigation |
|------|------------|
| Ungrounded / invented risk (critical) | grounding gate (offset-checked cited span); hard gate = 0; deterministic abstention |
| ToT no better than a flat fan-out (cost without value) | committed single-pass baseline + comparative gate; FinOps; depth adopted only if measured value |
| Eval invalidity (CUAD labels category, not "riskiest reading") | two-track eval; a bespoke ambiguous-clause gold set carries the ToT thesis; CUAD only gates detection |
| Prompt injection via the clause text | untrusted-clause boundary (FR2); bounds + disclaimer fixed in code |
| Over-abstention | min-overlap threshold tuned; abstention measured (safe side preferred, but not trivially) |
| Advisory score mistaken for a fact | grounded-span vs judged-score split; fixed non-binding disclaimer; human review of record |
| CUAD licensing / attribution | CC BY 4.0 attributed; only a small fixture committed; full set in R2 |
| Unbounded / runaway search cost | hard bounds (W x D x tokens) + `max_budget`; fail-safe stop |

## 12. Success criteria
A clause returns **ranked, cited, non-binding risk flags** with a fully inspectable explored tree, **or**
a **cited abstention**; **zero ungrounded risk** and **zero invented clause text**; the search is
**bounded** and its cost measured; and the project **answers honestly** whether ToT exploration surfaces
a riskier reading a single pass misses, and whether **depth** earns its cost. CI holds **ungrounded-risk
= 0** and **grounding = 100%**.

## 13. Next (BMAD)
Architecture: HLD (7-step) + **`lld.md`** (UML: class / sequence / state, design-pattern mapping) + ADRs
incl. the **framework ADR** (ToT via LangGraph vs a plain bounded recursive loop; and does **depth**
add value), the **authority-boundary ADR** (genuine-agency-by-design: no equivalence gate + grounded
span vs judged score + comparative baseline + human oversight), the **grounding + deterministic
abstention** ADR, the **untrusted-clause boundary**, temperature 0 for the deterministic parts, and a
**threat model**; hexagonal; bounds + fail-safe. Then sharded epics/stories. Own repo
`contract-clause-risk-explorer`.
