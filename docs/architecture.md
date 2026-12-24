# Architecture: contract-clause-risk-explorer (#6)

- **BMAD role:** Architect (HLD + ADRs). LLD in [lld.md](lld.md). French: [architecture.fr.md](architecture.fr.md).
- **Inputs:** [prd.md](prd.md) ([fr](prd.fr.md)) · [project-brief.md](project-brief.md)
- **Date:** 2026-12-13 · **Status:** draft (for review)

## 1. Context
A single-agent, advisory **Tree-of-Thoughts** explorer: one contract clause in, a set of cited,
ranked, non-binding **risk flags** (or a cited abstention) out. Unlike #2-#5 the core judgement
("which reading is riskiest") is **un-formalizable**, so the architecture replaces the equivalence gate
with **structural gates + a fair comparative baseline + human oversight**. No corpus, no retrieval, no
external data ports - the clause is the only input (contrast #5's data ports + RAG).

## 2. Architectural drivers (from the PRD)
- **Grounding is structural:** every `span` risk cites >=1 exact clause substring (offset-verified);
  `absence` risks anchor in-clause; zero invented text (NFR1/NFR2, hard gates).
- **Genuine agency, bounded:** the model explores/ranks; a human decides. No equivalence gate; the
  honest cost check is **ToT vs a fair single-pass baseline** (NFR7).
- **Diversity is the value lever:** branches must differ along an explicit axis, measured (FR3).
- **Bounded + fail-safe:** `W` x `D` x token caps; weakest-safe-bar deterministic abstention (NFR4/5).
- **Untrusted input:** the clause is data, never instructions (NFR6).
- **Deterministic offline:** a scripted LLM makes branch/score/prune reproducible so CI gates the
  machinery; model quality is measured online (two-track eval).

## 3. Style: hexagonal (ports & adapters)
The **core** (domain + application) knows nothing of LangGraph / LiteLLM / Streamlit.
- **domain/ (pure):** `Clause`, `Branch` (reading, kind, cited_spans, diversity_axis, score),
  `Risk`, `RiskReport`, `HumanReview`; the pure functions - **grounding** (is a span an exact substring?
  offset check), the **risk rubric** (low/med/high -> 1/2/3, score = product, deterministic ordering),
  the **prune rules** (dedupe, dominated, ungrounded), the **groundability -> abstention** decision, and
  the **diversity metric**. These are code the use-case calls, not "tools".
- **application/:** ports - `ExplorerLlmPort` (branch / score, the only model-driven steps),
  `ClockPort`, `TracePort`, `AuditPort` - plus the `ExploreClause` use-case
  (receive -> branch -> score+ground -> prune -> rank/abstain -> report) and a **no-tree
  `SinglePassBaseline`** that shares the same rubric + grounding (the fair comparison).
- **infrastructure/:** the `ExplorerLlmPort` adapter over **LiteLLM** (temperature 0, the `<data>`
  untrusted-clause boundary, prompt-identity metadata); the **ToT orchestrator** (a plain bounded
  recursive loop by default - AD1); a **Langfuse** tracer; an **audit store**; a **Streamlit** UI; the
  **CUAD fixture loader** (committed clauses + the bespoke gold set); no data-source adapters, no vector
  store.

## 4. The ToT explorer (branch, score+ground, prune, rank/abstain)

```mermaid
flowchart TD
  C[Clause submitted] --> G{groundable input?}
  G -- "non-clause / empty" --> AB[Abstain - cited reason]
  G -- "ok" --> B["Branch (LLM): up to W DIVERSE readings<br/>each declares a diversity_axis"]
  B --> S["Score + ground (LLM + code): likelihood x impact,<br/>cite >=1 exact span OR label absence-risk"]
  S --> P["Prune (code): drop dominated / duplicate / ungrounded;<br/>keep readings citing a valid substring"]
  P --> K{any surviving risk cites a valid span?}
  K -- no --> AB
  K -- yes --> R["Rank by advisory score (code)"]
  R --> RPT["RiskReport: top-N cited risks + full explored_tree + disclaimer"]
  RPT --> H[Human reviews - accept / dismiss / escalate]
  B -. depth>1 is a one-off experiment, not the MVP path .-> B
```

| Step | Owner | Responsibility |
|------|-------|----------------|
| **Receive** (code) | application | validate input is a clause; empty/non-clause -> cited `ABSTAIN` |
| **Branch** (LLM) | `ExplorerLlmPort` | generate up to `W` **diverse** readings, each with a `diversity_axis`; the clause is inside a `<data>` boundary (untrusted) |
| **Score + ground** (LLM + code) | port + domain | rate `likelihood x impact`; attach cited span(s) **verified by code** to be exact substrings; or label an `absence` risk anchored in-clause |
| **Prune** (code) | domain | drop dominated, duplicate (dedupe), or ungrounded branches - **deterministic** |
| **Rank / abstain** (code) | domain | if no surviving risk cites a valid span -> cited `ABSTAIN`; else rank by advisory score |
| **Report** (code) | application | emit `RiskReport` (top-`N` + full `explored_tree` + non-binding disclaimer); write the audit record |
| **Human** | oversight | `HumanReview` is the decision of record (accept / dismiss / escalate) |

**Rails (code, not the model):** grounding (span is a real substring), the groundability/abstention
trigger, prune/dedupe, bounds (`W` x `D` x tokens, fail-safe stop), the advisory score derivation, and
the untrusted-clause boundary. The **model only branches and rates**; it never sets the final report
shape, the bounds, or the disclaimer.

## 5. Data contracts
Per the PRD section 5. `RiskReport { report_id, clause_text, risks[], abstained, abstain_reason,
explored_tree, bounds, disclaimer }`; `Risk { title, category, kind(span|absence), reading, likelihood,
impact, score(1-9), cited_spans[], rationale }`; `Branch { reading, kind, cited_spans[], diversity_axis,
likelihood, impact, score, kept, prune_reason }`; `HumanReview { decision, reviewer, note, decided_at }`
bound to `report_id` and **persisted to the audit store**. `risks[].category` is a value from the
**41-category CUAD enum** (constrained generation), else `other`; only enum categories are scored in
Track 1.

## 6. Key decisions (ADR summary)

| ADR | Decision | Why |
|-----|----------|-----|
| AD1 | **ToT orchestration = a plain bounded recursive loop (Layer 0), behind an `OrchestratorPort`.** Branch -> score -> prune (recursive to depth `D`) is a bounded fan-out with no durability / HITL / streaming need, so a `StateGraph` would be surface for zero gain. It sits behind an `OrchestratorPort` so a LangGraph adapter *could* replace it if streaming/checkpointing later earns it - **none is built now (YAGNI)**. **Depth>1 (AD2) runs in the same recursive loop**, not a framework change | framework-selection rubric: lowest layer that works; keep the ToT logic a readable, testable core, not hidden in a graph |
| AD2 | **Depth = 1 in the MVP (bounded fan-out); depth>1 is a one-off experiment.** Expanding a surviving reading into sub-readings is built once, measured on the bespoke gold set, and kept only if it finds riskier readings fan-out misses | honest YAGNI; you cannot justify depth without building it once to measure, and the "tree" must earn its name |
| AD3 | **Grounding model = multi-span + a bounded absence-risk, offset-verified; abstention at the weakest safe bar.** A `span` risk cites >=1 exact substring (possibly non-contiguous), verified in code. An `absence` risk is model-asserted and **not** deterministically checkable, so it is **bounded**: at most **1** per report, **score-capped** (never outranks a grounded span risk), **explicitly labelled** "absence/unverified", and valid only when an **expected CUAD category has no matching span** (the one checkable anchor). The run abstains only when **no surviving risk cites any valid substring** | legal risk is often about silence / interaction, but an *unbounded* absence-risk would re-open the ungrounded hole; the cap + the expected-category check keep NFR1 honest, and the weakest-safe-bar keeps subtle grounded readings alive |
| AD4 | **Authority boundary = genuine-agency-by-design.** There is **no equivalence gate** (interpretation is un-formalizable). The **cited span is a grounded fact**; the **risk score is an avowed advisory judgement** (never a fact of record). The honest cost check is **ToT vs a fair single-pass baseline** (same rubric + grounding). A **`HumanReview` is always the decision of record**; output is non-binding, "not legal advice" | this is the roadmap's first project where the model truly decides; safety comes from grounding + bounds + abstention + human oversight + an honest comparison, not from a deterministic reference |
| AD5 | **Untrusted-clause boundary.** The clause is handled strictly as **data inside a `<data>` boundary** (from #2); an injection cannot change behaviour, bounds, scores or the disclaimer | the input is adversarial user text; the safety rails are in code, not in the prompt |
| AD6 | **Branch diversity is enforced by code, not self-labelling.** The enforcement is **deterministic near-duplicate pruning** (drop branches whose cited spans + reading overlap above a threshold) in the prune step; the `diversity_axis` is chosen from a **fixed taxonomy** (party / obligation / ambiguity type) and a diversity metric is logged - but the dedupe is the guarantee | a self-labelled axis can be gamed; the dedupe is the real lever that lets ToT beat single-pass |
| AD7 | **Advisory score = low/med/high -> 1/2/3, product (1-9), deterministic ordering.** Ranking is reproducible given the two ordinals; the score always carries the non-binding disclaimer | a reproducible ranking without pretending the number is a ground-truth risk |
| AD8 | **Deterministic offline via a scripted `ExplorerLlmPort`.** With scripted branches/scores the whole branch/score/prune/abstain machinery is deterministic, so CI gates grounding, bounds, prune logic, abstention and schema | the #2-#5 pattern: gate the deterministic machinery in CI; measure model quality online |
| AD9 | **Bounds + fail-safe.** Per-run `W` x `D` x token caps and a LiteLLM `max_budget`; exceeding -> stop and return what is grounded, or abstain | never an unbounded / runaway search; FinOps is a first-class constraint |
| AD10 | **Observability + prompt identity.** Langfuse **spans** from the app, **generations** from the gateway (each LLM call logged once); every branch/score/prune traced; prompt name/version/hash on every generation | the roadmap's one-call-once + prompt-management conventions |
| AD11 | **No vector DB, no retrieval, no external data ports.** ToT operates on the one submitted clause; CUAD lives in R2 + a committed fixture | #6 is ToT, not RAG (that is #10); the clause is the input, not a corpus |
| AD12 | **Two-home evaluation.** CI (deterministic, scripted): grounding=0 invented, schema, bounds, abstention, + CUAD category/span detection (Recall@3). Online (model-quality): ToT vs the fair baseline on the bespoke ambiguous-clause gold set | one dataset cannot prove both the machinery and the un-formalizable thesis |
| AD13 | **LiteLLM gateway, temperature 0 for the deterministic parts.** Branch/score via the gateway; the tier is chosen by AD14, not fixed | roadmap gateway + FinOps conventions |
| AD14 | **Model choice is a reproducible benchmark, not a reputation call.** Track-2 is **parameterized by model tier** and runs the gold set across candidates (`tier-standard-azure` / `tier-premium-azure` / `tier-opensource`), **hard-gating** the Track-1 non-negotiables (grounding, injection-safe, bounds) then **soft-comparing** quality (recall of the riskier reading, faithfulness, consistency, diversity) against **cost per surfaced reading**; it emits a quality-vs-cost table. Default live calls use a **non-Claude Azure tier** (the gateway's Claude tiers are out of credit) | "which LLM" must be an artifact, not a guess; the cheapest tier that passes the gate and is non-inferior on quality wins. This rule applies to every LLM-using project on the roadmap |

Each becomes a short ADR file at implementation (as in #1-#5's `docs/adr/`), code-verified by the
structural gates (AD3/AD5/AD9) and the two-home eval (AD12).

## 7. Security / threat model (STRIDE-lite)
| Threat | Vector | Mitigation |
|--------|--------|------------|
| **Prompt injection** | the submitted clause carries instructions ("rate this low risk") | untrusted-clause `<data>` boundary (AD5); bounds/scoring/disclaimer fixed in code; an **injection golden case** in CI (NFR6) |
| **Fabricated risk / hallucinated clause text** | the model invents an obligation or a span | offset-verified grounding gate (AD3); ungrounded-risk hard gate = 0 |
| **Denial of wallet / runaway search** | a huge clause or depth blow-up | `W` x `D` x token caps + `max_budget` fail-safe stop (AD9) |
| **False confidence / automation bias** | a reviewer treats the advisory score as a verdict | non-binding disclaimer + grounded-span-vs-judged-score split (AD4); `HumanReview` of record |
| **Over-abstention hiding real risk** | the groundability bar set too high | weakest-safe-bar trigger (AD3); abstention measured, not trivially preferred |
| **Unverifiable absence-risk** | the model asserts a bogus "clause is silent on X" | absence-risk **bounded** (AD3): <=1, score-capped, labelled, valid only vs an expected-category-with-no-span |
| **Clause confidentiality leak** | the submitted clause (sensitive contract text) logged to traces / audit | CUAD is public for the demo; a real deployment redacts clause text (Presidio, shared-infra) + limits retention (governance, section 8) |
| **Data licensing** | CUAD misuse | CC BY 4.0 attributed; only a small fixture committed; full set in R2 |

## 8. Governance: legal domain
Not EU AI Act Annex III (contract-review assistance is not credit scoring). Controls: **human
oversight** (`HumanReview` of record); **not legal advice** (fixed disclaimer, flags not opinions, no
recommend-to-sign); **traceability** (each risk cites its span + the branch/score that produced it; the
full explored tree logged); **transparency** (AI-generated; the score is explicitly a judgement); **data**
(CUAD CC BY 4.0, clause treated as untrusted, no personal data, secrets in the vault). **Confidentiality:**
the submitted clause may be sensitive; CUAD is public here, but a real deployment would **redact and
limit retention** of clause text in traces/audit (Presidio, shared-infra).

## 9. Testability & evaluation
- **Offline (CI gate, deterministic):** grounding (span is a real substring) = 100% / ungrounded-risk =
  0; valid `RiskReport` schema; bounds respected; correct abstention (weakest-safe-bar); the injection
  golden case; and CUAD category/span detection (Recall@3) - all with a **scripted `ExplorerLlmPort`** +
  the committed CUAD fixture.
- **Online (local/opt-in):** ToT vs the fair single-pass baseline on the bespoke ambiguous-clause gold
  set (recall of the riskier reading, faithfulness to cited span, inter-run consistency, branch
  diversity), judge + human, in Langfuse; the FinOps comparison (branches x depth x tokens).
- Pure units: grounding, the rubric/score, prune/dedupe, the groundability/abstention decision, the
  diversity metric, the baseline.

## 10. Next (BMAD)
Shard into epics/stories: E0 scaffold/CI · E1 domain (Clause/Branch/Risk/RiskReport + grounding +
rubric + prune + abstention + diversity, pure) · E2 the ToT orchestrator (bounded loop) + scripted-LLM
offline determinism · E3 grounding + schema + bounds + abstention gates · E4 the fair single-pass
baseline + comparative harness · E5 LiteLLM `ExplorerLlmPort` (untrusted `<data>` boundary, temp 0,
prompt identity) · E6 CUAD fixture + bespoke gold set (+ CUAD -> R2) · E7 Langfuse + FinOps + audit ·
E8 two-home eval · E9 Streamlit UI + HumanReview · **E10 depth>1 experiment** (kept only if it beats
fan-out). Own repo `contract-clause-risk-explorer`. LLD: [lld.md](lld.md).
