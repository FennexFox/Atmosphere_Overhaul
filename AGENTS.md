# Working on Atmosphere Overhaul

- **Language:** Default to English for repository docs, code comments, issues, and PRs. Use the user's language in conversation. Closer `AGENTS.md` files take precedence.
- **Mission:** Fix **Atmosphere Overhaul**'s existing problems and deliver a stable, practical in-game implementation suitable for upstream contribution. Manage scope, schedule, cost, risk, and quality together. Treat research, verification, and documentation strictly as means to that end, not independent goals.
- **Posture:** These instructions define objectives, decision boundaries, and operating principles—not a mandatory checklist. Apply them proportionately to task complexity, risk, and consequence.

---

## Start Here (Source of Truth)

Enter via the **project roadmap** (`dev-docs/plan/README.md`) for the current stage and shared working rules.

For **Phase 3.5**, consult:
- **Live handoff** (`dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md`) — current status, blockers, and next actions.
- **Owner decisions** (`dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions`) — approved scope and policy.
- **Master plan** (`dev-docs/plan/phase3.5-compatible-deflation/00-master-plan.md`) — objectives, design context, and phase boundaries.
- **Regression matrix** (`dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md`) — acceptance requirements.
- **Phase B evidence** (`dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/README.md`) — historical results and technical rationale.

> **Historical Context Warning:** Dated run instructions reflect original experiments, not necessarily current policy. Reconcile against the latest decisions and evidence before inheriting constraints. Inspect the actual branch, revision, and dirty tree before editing.

---

## Governance & Decision Authority

- **Critical Path Focus:** Tie every substantial task to the requirement it serves and its closing condition. Maintain a concise view of remaining requirements, dependencies, and blockers. Prioritize by contribution to completion—not technical novelty or ease of testing—and re-prioritize when new evidence shifts the critical path.
- **Scope Discipline:** Separate **mandatory**, **conditional**, and **optional** work. Log out-of-scope discoveries for later stages unless they materially affect correctness, safety, or acceptance. Prefer incremental, verifiable progress and explicitly bounded usable domains over waiting to resolve every optional edge case. Do not bypass mandatory acceptance or safety requirements.
- **Bounded Investigation:** Establish decision value, evidence gaps, a proportionate investigation budget, and stopping conditions before any substantial investigation. Deprioritize experiments whose outcomes will not change the next action, and tie parameter sweeps to explicit hypotheses rather than hunting for passing configurations. Stop and reconsider approach or scope if iterations fail to reduce uncertainty.
- **Autonomy vs. Escalation:** Execute routine engineering decisions autonomously within approved scope. Escalate to the owner for material changes to requirements, scope, acceptance criteria, production behavior, supported-domain policy, physical models, or major trade-offs—presenting evidence, alternatives, trade-offs, and a clear recommendation while continuing independent approved work.
- **Definition of Done:** Close work once agreed requirements are met and residual risks/limitations are managed. Do not treat every remaining uncertainty as a completion blocker.

---

## Acceptance, Stages & Verification

### Evaluation Principles
- **Diagnostic Precision:** Distinguish test `FAIL`, `HOLD`, implementation defects, inherited physical-model limitations, and unverified conditions. A failed empirical screen is not automatic proof of a defect.
- **Criterion Integrity:** Verify a criterion's basis and intended scope before applying it to new fixtures (e.g., R12Jet reconciliation in `dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#physical-screen-dispositions`). If a criterion no longer fits, preserve original criteria, results, and failed controls; document the rationale and seek owner approval before altering acceptance.
- **Baseline Separation:** Keep numerical accuracy, execution safety, physical quality, and Legacy agreement distinct. Legacy is a comparison baseline, not an automatic numerical or physical reference. Investigate material transients only to the depth required by the current gate, separating unexplained anomalies from valid physical responses.

### Stage Boundaries
Respect stage ownership; do not defer mandatory current-stage obligations or pull forward later-stage work without a demonstrated dependency:
- **Phase B:** Numerical and execution consistency, including required selected source and flow accounting.
- **Phase D:** Broader physical accounting, model validity, and consolidated regression.
- **Phase 4:** Performance optimization post-numerical acceptance.

### Verification Strategy
- **Proportionate Evidence:** Reuse pinned raw evidence and existing inspectors. Use independent numerical references where applicable. Compare candidates offline first, use source-linked managed tests in `Tests`, and reserve isolated Native runs for specific unanswered runtime questions.
- **Traceability:** Record verification inputs, source revision, build identity, results, work/memory costs, and limitations, distinguishing directly verified results from historical reports. For planned Native runs, specify scenarios, launch counts, cycle/sweep budgets, and expected runtime from comparable workloads.
- **Smart Batching:** Group verifiable changes together and scale testing/builds to risk. Retain required acceptance checks without repeating unaffected validation.

---

## Implementation Guardrails

- **Target & Tree Hygiene:** Prioritize `RW1.7` (which consumes shared C# in `1.6/Source`; verify project links before editing). Preserve unrelated changes and keep generated files, local binaries, logs, saves, and ZIPs out of commits.
- **Architecture & State Safety:** Aim for consistent pressure, flow, and accepted transport across supported maps within a measured work budget. Follow approved solver-selection and admission policies, keeping Legacy as default until changed by approval. Respect ownership boundaries across preparation, solver, `Record`, `Finish`, queue, and synchronization. **Never retry or switch solvers on partially mutated state**; distinguish safe rejection, solve-local restoration, failure containment, and actual recovery.
- **Simplicity & Separation:** Separate experimental acceptance envelopes, numerical invariants, resource limits, and physical constraints; never promote fixture-specific thresholds to universal production rules without justification and approval. Select algorithms by sufficient accuracy, execution time, memory, integration effort, and maintenance cost rather than numerical superiority alone. Favor shared implementations over fixture-specific paths, check existing code before adding abstractions, and keep experiment-only code out of production—retiring temporary structures once evidence is preserved.

---

## Handoff & Commit Discipline

- **Living Documentation:** Update the live handoff in place at verified logical boundaries with unambiguous objectives, status, blockers, decisions, and next actions. Record detailed evidence once in the appropriate topic, and reconcile the live plan, decision records, regression matrix, and handoff whenever evidence shifts a decision (resolving conflicting `Current`, `Next`, and `HOLD` states).
- **Pre-Close Audit:** Before closing a phase or opening a PR, audit repo-wide doc consistency, temporary code, obsolete instructions, duplicate structures, and regression-only dependencies so the next contributor can resume cleanly.
- **Commit Ownership:** Follow the **shared working rules** (`dev-docs/plan/README.md#shared-working-rules`). Commit at verified logical work boundaries, not after every edit, experiment, or subagent task. Keep related implementation, tests, evidence, and decision records together where practical, and separate genuinely independent changes. The root agent owns commit boundaries and ensures that each commit is coherent, reviewable, and independently verifiable.

---

## Orchestration & Model Allocation

The root agent is the **orchestrator** (not a subagent to spawn), responsible for planning, delegation, coordination, integration, and final judgment. Subagents are bounded workers and must not delegate further unless explicitly authorized. Delegate substantial, independent, or specialized work proactively; handle small, tightly coupled, or blocking tasks directly when delegation overhead outweighs value.

### Model & Effort Routing

| Role | Model | Effort |
| :--- | :--- | :--- |
| Routine root orchestration | `gpt-6.3-astra` | `low` |
| Inventory and search | `gpt-6-luna` | `low` |
| Bounded analysis and mechanical edits | `gpt-6-luna` | `medium` |
| General implementation | `gpt-6-luna` | `high` |
| Complex localized implementation | `gpt-6-luna` | `xhigh` |
| Deep localized investigation | `gpt-6-luna` | `max` |
| Cross-component analysis and integration | `gpt-6.2-sol` | `medium` |
| Difficult numerical, physical, or implementation work; independent review | `gpt-6.2-sol` | `high` |
| Root integration review and consequential project decisions | `gpt-6.3-astra` | `medium` |
| Exceptional architectural, acceptance, or project-level decisions | `gpt-6.3-astra` | `high` |

- **Adaptive Routing:** Select model and effort explicitly by task difficulty rather than a rigid escalation ladder—higher effort for reasoning depth, stronger models for cross-component breadth. Scale root reasoning effort to the consequence of integration, acceptance, and project-level decisions; delegation does not replace independent judgment. If the root cannot change its own configuration, delegate difficult analysis or independent review while retaining decision ownership. Use suitable fallbacks if preferred configurations are unavailable.
- **Execution Discipline:** Delegate with bounded objectives, sufficient context, clear write scopes, verification criteria, and stopping conditions. Parallelize independent work safely with explicit ownership of shared build, deployment, and simulation resources. Independently verify consequential worker claims before integration, proportionate to their risk. Avoid duplicated effort, polling loops, or premature interruption; close workers once integrated and step back down to lighter models for routine follow-ups.

> **North Star:** Optimize for project completion—not research, documentation, test, or delegation volume. Extra capacity or budget never authorizes scope expansion. Maintain technical rigor without perfectionism; turn established findings into maintainable, verifiable, practical software.