# Working on Atmosphere Overhaul

Use the user's language in conversation. Use English by default for repository docs, code comments, issues and PRs. Closer `AGENTS.md` files take precedence.

**Mission.** Stop the violent airflow reversals and cooling that can occur when ducts connect complex rooms. Deliver a stable, playable RW1.7 fix that is small enough to review upstream. Judge the same build on the original symptom, unaffected rooms, accepted transport, timely updates and safe edits and reloads. Treat research, tests and documentation as tools for reaching that outcome. Apply these principles proportionately to risk.

## Start Here (Source of Truth)

Enter through the [project roadmap and shared rules](dev-docs/plan/README.md). Inspect the actual branch, revision and staged, unstaged and untracked changes before editing.

For Phase 3.5, use these sources in order.

1. [Live handoff](dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md) owns the active decision, remaining gaps and next action. Match it to the latest user instruction.
2. [Playability review](dev-docs/plan/phase3.5-compatible-deflation/05-playability-review.md) explains the failure, alternatives, cost evidence and stopping rules. Read it before choosing a solver or scheduling task.
3. [Owner decisions](dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions) define approved scope. Apply the relevant [regression gates](dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md) with those amendments. A proposed experiment does not grant permission. Honor approval already given for the specific work.
4. Use the [master plan](dev-docs/plan/phase3.5-compatible-deflation/00-master-plan.md) for the path from reproduction to ordinary play and the [Phase B index](dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/README.md) for the relevant evidence. Historical “current”, “next”, commands and launch budgets in protocols or test READMEs expire with their checkpoint. The newest experiment number does not set priorities.

## Governance & Decision Authority

- **Choose work by its effect on delivery.** Identify the requirement, missing evidence, decision it changes, budget and stopping condition. Keep one active decision in the handoff. Separate mandatory work from conditional dependencies and optional improvements. Record unrelated discoveries briefly for later.
- **Prefer the smallest adequate change.** Compare feasible choices on accuracy, whole-update time, memory, integration risk and maintenance. Reuse existing code and verified controls. Require a demonstrated dependency before expanding into global tick control, batching, persistence or new physics. Preserve outstanding safety obligations on affected paths.
- **Bound experiments.** Compare like inputs and challenge a promising result with known failures. Stop if results cannot change the decision, assumptions fail or further iterations stop reducing uncertainty. Avoid tuning fixtures to pass. Close completed work once requirements are met and residual risks are managed.
- **Use approved autonomy.** Handle routine work within scope. Escalate material changes to requirements, acceptance, supported domain, solver selection, production behavior, physics or major trade-offs with evidence, alternatives and a recommendation. Continue independent authorized work. Keep a limited experiment separate from any decision to deploy it.

## Acceptance, Stages & Verification

- **Preserve criteria.** Distinguish FAIL, HOLD, unverified conditions, defects and inherited model limitations. Preserve original screens and failed controls. Check applicability and [approved dispositions](dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#physical-screen-dispositions) before applying a screen elsewhere. Document the rationale and obtain owner approval before changing acceptance. Fixture limits do not define universal production rules.
- **Measure the symptom.** Track sustained signed flow and pressure excursions, cooling, wind, damage and recovery under documented forcing. A transient reversal can decay. Check individual cells and unrelated regions against independent references. Room sums can hide cancellation. Keep numerical accuracy, execution safety, physical quality and Legacy comparisons distinct.
- **Measure feasibility early.** Late updates change inputs. Separate equal-input numerical comparisons from ordinary play at matched elapsed ticks. Report represented time, source ticks, synchronization gaps, end-to-end cost and allocation alongside TPS and frame tails when available. Label estimates, missing evidence and provisional goals. The six-tick Normal example is workload-specific.
- **Keep phase boundaries.** Phase B owns numerical and execution consistency, selected source and flow accounting and authorized feasibility checks. Feasibility alone cannot close B. Phase D owns broader physical accounting, model validity and consolidated regression. Phase 4 measures sustained performance after Phase 3.5 acceptance and optimizes demonstrated bottlenecks. [Phase 5](dev-docs/plan/phase5-upstream-review/00-master-plan.md) verifies the staged package and reports upstream contribution and release readiness separately. Preparation grants no permission to submit or publish.
- **Scale verification.** Reuse pinned raw evidence and inspectors. Compare offline first, then use source-linked managed tests in `Tests`. Reserve isolated Native launches for specific unresolved runtime questions. State scenarios, launch count, cycle and sweep budget and runtime estimate from comparable workloads. Batch related checks and avoid repeating unaffected validation.
- **Keep evidence attributable.** Record the relevant revision and dirty inputs, build and fixture identities, settings, actual work, memory costs, outcomes and limitations. Distinguish direct checks from historical results, a frozen correction from a trajectory and a queued transfer from accepted delivery.

## Implementation Guardrails

- Prioritize RW1.7. Verify [project links](1.7/Source/AtmosphereOverhaul.csproj) before editing shared C# under `1.6/Source`. Preserve unrelated changes, inactive dispatch and existing saves. Keep generated files, binaries, logs, saves and archives out of commits.
- Preserve the physical model and current admission policy. Legacy stays default until explicitly changed. Use the same current operator for pressure and flow, preserve valid aggregate resolution and check the actual stored pressure through `Record`, `FinishStep`, queue and synchronization.
- Establish eligibility and resources before mutation. **Never retry or switch solvers on partially mutated state.** Distinguish safe rejection, solve-local restoration, containment and whole-cycle recovery. Keep production execution independent of regression probes and test-only decisions. Retire temporary structures once the evidence is preserved.

## Handoff & Commit Discipline

- Replace the live snapshot at a verified logical boundary. State what changed, what remains open, who owns the decision, the next bounded action and when to stop. Record detailed evidence once. Reconcile conflicting guidance and update the owning decision or gate only when authorized.
- Before closing a phase or opening a PR, audit document consistency, obsolete instructions, duplicate structures, temporary code and regression-only dependencies.
- Follow the [shared working rules](dev-docs/plan/README.md#shared-working-rules). The root agent commits at verified logical boundaries. Keep related implementation, evidence, tests and decisions together where practical. Separate independent changes and keep each commit reviewable and verifiable.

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
