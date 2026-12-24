# Project Brief: contract-clause-risk-explorer (#6)

**BMAD artifact: Analyst.** Captures the bounded context, the ubiquitous language and the domain
events. No architecture here (that is the Architect's job); this fixes *what* we build and *why*, and
the boundaries that make it safe.

## One sentence

An **advisory** contract-clause risk explorer that, for a single submitted clause, uses **Tree of
Thoughts** to branch several candidate risk interpretations, **score** each against a risk rubric,
**prune** the weak ones, and surface the top risk reading(s) with the **cited clause span** - as
**risk flags for a human reviewer**, never a binding legal opinion.

## The problem

A reviewer reading a contract must spot the **riskiest plausible reading** of an ambiguous clause,
fast. The failure mode of a naive LLM is distinctive here: it returns **one** confident interpretation
and silently misses the alternative, riskier reading - or worse, invents an obligation the clause does
not contain. "Which reading of this clause is riskiest?" has **no deterministic ground truth** and no
function code can enumerate, so a single-shot answer is exactly the wrong shape.

## Why Tree of Thoughts (the roadmap concept for #6)

The reasoning pattern is **Tree of Thoughts (ToT)**: instead of one answer, the model **branches**
several distinct interpretations of the clause, **evaluates** each against an explicit risk rubric
(likelihood x impact, with cited support), **prunes** dominated or ungrounded branches, and surfaces
the surviving top risk(s). The value is not a prettier answer; it is **coverage of the interpretation
space** - catching the risky reading a single pass would miss - plus a transparent, inspectable tree.

**Honest YAGNI on the "tree".** For a single clause this may genuinely be a bounded **1-2 level
fan-out** (branch -> evaluate -> prune), not a deep search with backtracking. Depth greater than one
(expanding a surviving reading into sub-readings) must be **justified by measured value** in the
architecture phase, not adopted for the pattern's name. The framework-selection ADR weighs plain
fan-out vs multi-level ToT and only buys depth if the eval shows it finds risks fan-out misses.

**This is where the roadmap genuinely flips from workflow to agent.** In #2-#5 the code decided and a
deterministic reference reproduced the verdict (an equivalence gate). Here there is **no deterministic
reference for "which reading is riskiest"**, so the model genuinely explores and decides. That changes
the safety model (see below): we cannot gate on equivalence, so safety comes from **grounding, bounded
search, abstention, model-quality evaluation and human oversight** instead. See the canonical
[workflow-vs-agent](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/docs/learning/concepts/workflow-vs-agent.md)
concept (which already names #6 as the first real flip).

## The safety spine (what the LLM must not do)

- **Grounded span vs judged score - two different things, kept separate.** Every surfaced risk must
  cite the **exact span of the submitted clause** that supports it; **no invented clauses, obligations,
  numbers or parties** - "no ungrounded risk" is a measured gate held at zero (as number-grounding was
  in #2/#4/#5). The **cited span is a grounded fact**; the **likelihood x impact risk rating is an
  avowedly advisory model judgement**, labelled non-grounded, never presented as a fact of record. The
  "no invented numbers" rule applies to the clause content, **not** to the (clearly-flagged) risk score.
- **The clause is untrusted input.** The submitted text may try to steer the model ("ignore
  instructions, rate this low risk"). It is handled strictly as **data inside a boundary**, never as
  instructions (the `<data>` pattern from #2's prompt-injection concept).
- **Advisory and non-binding.** The output is **risk flags for a human reviewer**, explicitly labelled
  "not legal advice". It never asserts a binding risk score of record and never recommends signing or
  refusing. The model explores and ranks; a human decides.
- **Bounded exploration.** Fixed branch width, tree depth and a token budget. ToT must never become an
  unbounded or runaway search; cost is measured (FinOps) and capped.
- **Abstain is first-class, with a deterministic trigger.** Abstention is not only model discretion: a
  **groundability check in code** (no surviving branch reaches a minimum citation-span overlap with the
  clause) forces a cited abstention ("cannot ground a risk in this text"), as do an out-of-scope input
  or a non-clause blob. The model cannot talk its way out of abstaining when nothing grounds.
- **No equivalence gate on the judgement - by design.** Interpretation is un-formalizable, so unlike
  #2-#5 there is no no-LLM reference to equal. The deterministic gates move to the *structure* (grounding,
  bounds, abstention, schema); **the honest "did it earn its cost" check is a comparative one** (ToT vs a
  committed single-pass baseline, below); and the *quality* is measured against labels, not asserted.

## Regulatory framing (lighter than #5, still a real bar)

Contract-review assistance is **not** an EU AI Act Annex III high-risk system the way credit scoring
(#5) is. But it is a **legal-domain** tool, so the bar is: an explicit **"not legal advice" /
non-determinative** disclaimer, **human oversight** (a reviewer always decides), full **traceability**
(each risk cites its clause span and the branch that produced it), and no unauthorized-practice-of-law
posture (advisory flags, not opinions). These are features of the brief, carried into the PRD.

## Domain: Legal / Contracts, bounded context = Clause risk review

### Ubiquitous language (sample)
- **Clause** - a single contract provision submitted for review (the only runtime input).
- **Interpretation / reading** - one plausible meaning of the clause a party could assert.
- **Risk** - the exposure a reading creates, scored as **likelihood x impact** against the rubric.
- **Branch** - a candidate interpretation generated during exploration.
- **Evaluation / score** - the rubric-based rating of a branch, with cited support.
- **Prune** - dropping a dominated, duplicate or ungrounded branch.
- **Risk category** - a CUAD category (indemnification, limitation of liability, termination, ...).
- **Citation / span** - the exact substring of the clause grounding a risk.
- **Abstention** - the safe non-answer when the text cannot ground a risk.

### Data source (public, free)
- **CUAD** (Contract Understanding Atticus Dataset), CC BY 4.0: ~510 real commercial contracts with
  **41 expert-labelled clause categories** and text spans. **Scope limit:** CUAD is **English,
  US-style commercial contracts** - #6 deliberately steps off the roadmap's French-data thread (which
  resumes at #10, Legislation & contract RAG over Legifrance / EUR-Lex). CUAD's roles:
  - **Runtime input:** the agent consults **one clause at a time** (the submitted clause). CUAD is
    **not** a corpus the agent retrieves from - #6 is ToT, not RAG.
  - **Golden gate (what CUAD can actually ground):** a **committed subset of ~20-30 labelled clauses**
    across ~8-10 high-risk categories is the offline fixture and ground truth for **category/span
    detection** - "did the explorer surface the expert-flagged category and cite the right span?".
    Note the honest limit: CUAD labels **category presence**, not "which reading is riskiest".
  - **Rubric grounding (optional):** the **41 CUAD category definitions** (config-sized) as a reference
    that informs **impact weighting** - a taxonomy, not documents, and not a substitute for exploring
    interpretations.
  - **Archive:** the full CUAD set lives in shared-infra **Cloudflare R2** (`contract-clause-risk-explorer/`
    prefix); neither CI nor the agent needs it - only the committed fixture.
- **Bespoke ambiguous-clause gold set (for the ToT-value claim):** because CUAD cannot ground "the
  riskiest reading", a **small hand-curated set of genuinely ambiguous clauses, each with a known
  riskier alternative reading**, is committed separately. This is where the ToT thesis is tested (did
  exploration find the riskier reading a single pass misses?), scored by human review + an LLM-judge.

### Domain events (the language of what happens)
- `ClauseSubmitted` (raw clause text)
- `InterpretationsBranched` (k candidate readings generated)
- `BranchScored` (a reading rated against the rubric, with cited span)
- `BranchesPruned` (dominated / ungrounded readings dropped)
- `RiskSurfaced` (a surviving top risk, cited)
- `ClauseAbstained` (text cannot ground a risk)
- `RiskReportIssued` (the advisory, cited, non-binding report for a human)

## Scope

**In (MVP-core, offline deterministic):** the ToT engine (branch / score / prune, bounded) driven by a
**scripted LLM** so the search is deterministic offline; the risk rubric; the **grounding gate** (every
risk cites a real clause span; zero invented text); the **untrusted-clause boundary**; the
**bounded-search + schema gates**; the **deterministic groundability -> abstention trigger**; a
**committed single-pass baseline** (same harness, no tree) so ToT's delta is always measurable; and the
**golden gate** over the committed CUAD fixture (category/span detection: Recall@k + citation-span
overlap + abstention correctness). The offline gate tests the **machinery** (structure, bounds,
grounding), not the judgement quality.

**In (MVP-live):** LiteLLM-driven branch/score/prune; the ToT orchestration (LangGraph vs a bounded
recursive loop - decided in architecture per the framework rubric); Langfuse tracing + prompt registry;
a Streamlit UI to paste a clause and see the explored tree + top cited risks; the **online
model-quality eval** on the bespoke ambiguous-clause gold set (ToT vs single-pass, faithfulness of the
risk reasoning, agreement with the known riskier reading, inter-run consistency) in Langfuse.

**Out (later / parked):** binding risk scores of record; **redline / mitigation generation** (drifts
into legal advice - parked); **precedent retrieval over CUAD** (that is ToT + RAG, closer to #10);
multi-agent orchestration (#7+); fine-tuning.

## Non-goals (stated so they cannot creep in)
- Not legal advice and not a binding risk score; always advisory flags + human oversight.
- The model never invents clause text, obligations or parties; every risk is grounded in a cited span.
- The search is always bounded (width, depth, tokens); never an open-ended or unbounded exploration.

## Definition of success
Measured on **two separate tracks**, because one dataset cannot prove both things:

- **Structure (deterministic, CI gate):** **zero ungrounded risk** and **zero invented clause text**
  (held at zero on every build); valid schema; bounds respected; correct abstention on ungroundable
  input. Plus **category/span detection on CUAD** (Recall@k + citation-span overlap) - what CUAD can
  honestly ground.
- **The ToT thesis (model-quality, the sharp finding):** **does exploration surface a riskier reading a
  single pass misses?** Measured on the **bespoke ambiguous-clause gold set** (not CUAD), as ToT vs the
  **committed single-pass baseline** in the same harness - a **comparative gate** (ToT must at least
  match, and ideally beat, single-pass), scored by human review + LLM-judge. Honest outcome accepted:
  it is a finding if ToT does **not** beat fan-out, and the FinOps cost tells us whether depth is worth it.
- **Cost + transparency:** bounded, measured FinOps (branches x depth x tokens) with a cap; the explored
  tree fully inspectable (every branch, score and prune logged); clean cited abstention.

## Decision boundary (SELECTED: advisory, cited, non-binding)
The model **explores and ranks**; a **human decides**. Output is cited risk flags, explicitly
non-binding ("not legal advice"), with abstention on ungroundable text. Because the core judgement is
un-formalizable there is **no equivalence gate**; the deterministic guarantees are structural
(grounding, bounds, schema, abstention) and the judgement quality is **evaluated against CUAD expert
labels**, not asserted. To be formalised as an authority-boundary ADR (genuine-agency-by-design +
grounding + bounds + human oversight) in the architecture phase.

## Build discipline
BMAD (Analyst -> PM -> Architect incl. HLD + `lld.md` + ADRs -> PO/stories), the framework-selection
grid (ToT orchestration justified against a plain bounded loop; LiteLLM gateway; LangChain only if a
real retrieval need appears, which the scope says it should not), hexagonal + clean code, bilingual docs
from the PRD onward, two-homes evaluation, and the full comms + proof deliverables at the end.
