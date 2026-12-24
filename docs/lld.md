# LLD: contract-clause-risk-explorer (#6)

Low-level design for the HLD in [architecture.md](architecture.md). UML (class / sequence / state) +
the design-pattern mapping. English only (the BMAD prose is bilingual in prd / architecture).

## Module layout (hexagonal)
```
src/contract_clause_risk_explorer/
  domain/        models (Clause, Span, Branch, Risk, RiskReport, HumanReview; enums) ·
                 grounding (span-is-substring, overlap) · rubric (level->int, score, order) ·
                 prune (dedupe / dominated / ungrounded) · abstain (groundability) · diversity (metric)
  application/   ports (ExplorerLlmPort, OrchestratorPort, ClockPort, TracePort, AuditPort) ·
                 ExploreClause (the ToT use-case) · SinglePassBaseline (fair, no tree)
  infrastructure/ litellm_explorer (ExplorerLlmPort over LiteLLM, <data> boundary, temp 0) ·
                 orchestrator (BoundedLoopOrchestrator: OrchestratorPort; LangGraph adapter not built) ·
                 langfuse_trace · audit · fixtures (CUAD loader + bespoke gold) · settings
  prompts.py     versioned registry (branch / score system prompts; identity on every call)
  app.py         composition root (explore / baseline / build_*)
```

## Class diagram
```mermaid
classDiagram
  class RiskKind { <<enum>> span; absence }
  class Level { <<enum>> low; med; high }
  class Decision { <<enum>> accept_flags; dismiss; escalate }

  class Span { +text: str; +start: int; +end: int }
  class Clause { +text: str; +contract_type: str? }
  class Branch {
    +reading: str; +kind: RiskKind; +cited_spans: Span[]; +diversity_axis: str
    +likelihood: Level; +impact: Level; +score: int; +kept: bool; +prune_reason: str?
  }
  class Risk {
    +title: str; +category: str; +kind: RiskKind; +reading: str
    +likelihood: Level; +impact: Level; +score: int; +cited_spans: Span[]; +rationale: str
  }
  class RiskReport {
    +report_id: str; +clause_text: str; +risks: Risk[]; +abstained: bool
    +abstain_reason: str?; +explored_tree: Branch[]; +bounds: Bounds; +disclaimer: str
  }
  class HumanReview { +decision: Decision; +reviewer: str; +note: str; +decided_at: datetime }

  class CandidateReading { +reading: str; +kind: RiskKind; +diversity_axis: str }
  class RatedReading { +likelihood: Level; +impact: Level; +candidate_spans: Span[] }
  class ExplorerLlmPort { <<interface>> +branch(clause, W): CandidateReading[]; +score(clause, reading): RatedReading }
  class OrchestratorPort { <<interface>> +explore(clause, W, D): Branch[] }
  class BoundedLoopOrchestrator { +explore(clause, W, D): Branch[] }
  class ClockPort { <<interface>> +now(): datetime }
  class TracePort { <<interface>> +span(name); +flush() }
  class AuditPort { <<interface>> +record(r: RiskReport); +record_review(hr: HumanReview) }

  class ExploreClause {
    -llm: ExplorerLlmPort; -orch: OrchestratorPort; -clock; -trace; -audit; -bounds: Bounds
    +run(clause: Clause): RiskReport
  }
  class SinglePassBaseline { -llm: ExplorerLlmPort +run(clause: Clause): RiskReport }

  OrchestratorPort <|.. BoundedLoopOrchestrator
  ExploreClause ..> ExplorerLlmPort
  ExploreClause ..> OrchestratorPort
  BoundedLoopOrchestrator ..> ExplorerLlmPort
  ExploreClause --> RiskReport
  SinglePassBaseline ..> ExplorerLlmPort
  RiskReport "1" o-- "*" Risk
  RiskReport "1" o-- "*" Branch
  Risk "1" o-- "*" Span
  Branch "1" o-- "*" Span
  HumanReview ..> RiskReport : reviews
```

## Sequence (one exploration)
```mermaid
sequenceDiagram
  participant U as Caller/UI
  participant E as ExploreClause
  participant O as ToTOrchestrator
  participant L as ExplorerLlmPort (LiteLLM)
  participant D as domain (grounding/rubric/prune/abstain)
  participant A as AuditPort
  U->>E: run(clause)
  E->>D: validate groundable input
  alt non-clause / empty
    E-->>U: RiskReport(abstained, reason)
  else ok
    E->>O: explore(clause, W, D=1)
    O->>L: branch(clause<in data boundary>, W)  // diverse readings
    L-->>O: Branch[] (+ diversity_axis)
    loop each branch
      O->>L: score(clause, reading)
      L-->>O: likelihood, impact, candidate spans
      O->>D: ground spans (exact substring?) + rubric score
      D-->>O: cited_spans (verified) | mark ungrounded
    end
    O->>D: prune (dedupe / dominated / ungrounded)
    D-->>O: surviving branches
    O-->>E: explored_tree
    E->>D: any surviving risk cites a valid span?
    alt none
      E-->>U: RiskReport(abstained, reason)
    else yes
      E->>D: rank by advisory score
      E->>A: record(report)
      E-->>U: RiskReport(top-N risks + explored_tree + disclaimer)
    end
  end
```

## State (exploration lifecycle)
```mermaid
stateDiagram-v2
  [*] --> Received
  Received --> Abstained: non-clause / empty
  Received --> Branched: diverse readings generated
  Branched --> Scored: rated + spans grounded
  Scored --> Pruned: dedupe / dominated / ungrounded dropped
  Pruned --> Abstained: no surviving risk cites a valid span
  Pruned --> Ranked: >=1 grounded risk survives
  Ranked --> Reported: RiskReport emitted + audited
  Abstained --> Reported: cited abstention emitted
  Reported --> Reviewed: HumanReview recorded
  Reviewed --> [*]
```

## Design-pattern mapping
| Pattern | Where | Why |
|---------|-------|-----|
| **Ports & Adapters (hexagonal)** | `application/ports.py` + `infrastructure/*` | the core (grounding, rubric, prune, abstain) never imports LiteLLM / LangGraph / Streamlit |
| **Strategy** | `OrchestratorPort` (`BoundedLoopOrchestrator`) vs `SinglePassBaseline`; fan-out vs depth>1 | swap the exploration strategy without touching the use-case; the baseline is a strategy for the fair comparison; a LangGraph orchestrator could slot in behind the same port |
| **Pipeline / Template Method** | branch -> score+ground -> prune -> rank/abstain | a fixed ordered skeleton; only branch/score vary (the model steps) |
| **Specification** | `prune` + `abstain` (grounded? dominated? duplicate?) | composable boolean rules over branches, pure and unit-testable |
| **Value Object** | `Span`, `Branch`, `Risk`, `RiskReport` (frozen pydantic) | immutable, self-validating data; equality by value |
| **Adapter** | `litellm_explorer` | wraps the gateway behind `ExplorerLlmPort`; the `<data>` boundary lives here |
| **Null Object** | `NoopTrace` (default `TracePort`) | offline/CI needs no Langfuse; tracing is best-effort |
| **Guarded / fail-safe** | bounds (`W` x `D` x tokens) + weakest-safe-bar abstention | never an unbounded search; never a guess when nothing grounds |

## Key invariants (enforced in code, checked in CI)
1. **Grounded span + bounded absence:** every `span` risk's `cited_spans[i].text == clause_text[start:end]`
   (exact). An `absence` risk is **bounded** - at most 1 per report, score-capped (never outranks a
   grounded span risk), labelled "absence/unverified", and valid only when an expected CUAD category has
   no matching span. Ungrounded `span`-risk count = 0.
2. **No equivalence gate, no deterministic verdict anchor (by design):** interpretation is
   un-formalizable. The **deterministic** part is the structural gates (grounding, bounds, schema,
   abstention) run with a scripted LLM; the **fair single-pass baseline** is an **online comparative
   measure** (LLM vs LLM), not a deterministic gate.
3. **Advisory score:** `score = level_to_int(likelihood) * level_to_int(impact)` in `[1,9]`,
   deterministic ordering; always emitted with the non-binding disclaimer.
4. **Bounds:** `len(branches) <= W`, depth `<= D` (1 in MVP), tokens `<= budget`; exceed -> stop/abstain.
5. **Abstention (weakest safe bar):** abstain iff no surviving risk cites any valid substring.
6. **Untrusted clause:** the clause only ever reaches the model inside the `<data>` boundary; rails are
   code, not prompt.
7. **Diversity by dedupe:** near-duplicate branches (cited-span + reading overlap above a threshold) are
   pruned in code; the `diversity_axis` (fixed taxonomy) + the logged metric are secondary - the dedupe
   is the guarantee.

## Files to create (traces the stories)
`domain/{models,grounding,rubric,prune,abstain,diversity}.py` · `application/{ports,explore,baseline}.py`
· `infrastructure/{litellm_explorer,orchestrator,langfuse_trace,audit,fixtures,settings}.py` ·
`prompts.py` · `app.py` · `evals/` (structural gate + CUAD detection + bespoke gold) ·
`tests/` (pure units + scripted-LLM machinery gate + opt-in online) · `data/` (CUAD fixture + gold set).
