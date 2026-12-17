# Working on Atmosphere Overhaul

Shared instructions for every coding agent in this repository (Codex reads `AGENTS.md` directly; Claude Code reads it as its project instructions while no `CLAUDE.md` exists). A closer `AGENTS.md` takes precedence. Converse in the user's language; write repository docs, code comments, issues and PRs in English.

## 1. Mission

Stop the violent airflow reversals and cooling that can occur when ducts connect complex rooms. Deliver a stable, playable RW1.7 fix that is small enough to review upstream. Judge one identified build on the original symptom, unaffected rooms, accepted transport, timely updates and safe edits and reloads. Research, tests and documentation are tools for that outcome. Apply these rules in proportion to risk.

## 2. Sources of Truth

Inspect the actual branch, revision and staged, unstaged and untracked changes before editing. Then read, in this order:

1. **Roadmap** — [dev-docs/plan/README.md](dev-docs/plan/README.md): destination, phase sequence and [shared working rules](dev-docs/plan/README.md#shared-working-rules).
2. **Live handoff of the active phase** — the active decision, remaining gaps and next action. For trial work, cross-check the relevant dated TR entries in owner decisions before resuming. If the handoff lags, use the latest applicable owner direction and verified evidence.
3. **Owner decisions** — approved scope. A proposed experiment does not grant permission; approval already given for specific work stands.
4. **Regression gates** — acceptance, applied with the owner's amendments.
5. **Master plan and evidence indexes** — background and history only. Historical "current", "next", commands and budgets expire with their checkpoint; the newest experiment number does not set priorities.

Active phase (update this block when the phase changes): **Phase 3.5** —
[handoff](dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md) ·
[playability review](dev-docs/plan/phase3.5-compatible-deflation/05-playability-review.md) (read before choosing a solver or scheduling task) ·
[owner decisions](dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions) ·
[regression matrix](dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md) ·
[master plan](dev-docs/plan/phase3.5-compatible-deflation/00-master-plan.md) ·
[trial readiness](dev-docs/plan/phase3.5-compatible-deflation/trial-readiness.md).

## 3. Decision Authority

- **Choose work by its effect on delivery.** Name the requirement, missing evidence, the decision it changes, the budget and the stopping condition. Keep one active decision in the handoff. Separate mandatory work, conditional dependencies and optional improvements; note unrelated discoveries briefly for later.
- **Prefer the smallest adequate change.** Compare options on accuracy, whole-update time, memory, integration risk and maintenance. Reuse existing code and verified controls. Expand into global tick control, batching, persistence or new physics only on a demonstrated dependency.
- **Bound experiments.** Compare like inputs and challenge promising results with known failures. Stop when results cannot change the decision, assumptions fail or iterations stop reducing uncertainty. Never tune fixtures to pass.
- **Escalate material changes.** Routine work within approved scope proceeds. Changes to requirements, acceptance, supported domain, solver selection, production behavior, physics or major trade-offs go to the owner with evidence, alternatives and a recommendation. Keep a limited experiment separate from any decision to deploy it.

## 4. Verification & Evidence

- **Preserve criteria.** Distinguish FAIL, HOLD, unverified conditions, defects and inherited model limitations. Keep original screens and failed controls. Check applicability and [approved dispositions](dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#physical-screen-dispositions) before reusing a screen. Changing acceptance needs a documented rationale and owner approval. Fixture limits are not universal production rules.
- **Measure the symptom.** Track sustained signed flow and pressure excursions, cooling, wind, damage and recovery under documented forcing; a transient reversal can decay. Check individual cells and unrelated regions against independent references (room sums hide cancellation). Keep numerical accuracy, execution safety, physical quality and Legacy comparisons distinct.
- **Measure feasibility early.** Separate equal-input numerical comparisons from ordinary play at matched elapsed ticks. Report represented time, source ticks, synchronization gaps, end-to-end cost and allocation, plus TPS and frame tails when available. Label estimates and provisional goals.
- **Scale verification.** Offline first, then source-linked managed tests in `Tests`, then isolated Native launches only for specific runtime questions. State scenarios, launch count, budgets and runtime estimate. Batch related checks; do not repeat unaffected validation.
- **Keep evidence attributable.** Record revision and dirty inputs, build and fixture identity, settings, actual work, memory cost, outcome and limitations. Distinguish direct checks from historical results and queued transfers from accepted delivery.
- **Respect phase boundaries.** Each phase owns its gates (see the roadmap). Feasibility alone cannot close a phase. Preparation grants no permission to submit, activate or publish.

## 5. Implementation Guardrails

- Prioritize RW1.7. Verify [project links](1.7/Source/AtmosphereOverhaul.csproj) before editing shared C# under `1.6/Source`. Preserve unrelated changes, inactive dispatch and existing saves. Keep generated files, binaries, logs, saves and archives out of commits.
- Preserve the physical model and current admission policy. Legacy stays default until explicitly changed. Use the same current operator for pressure and flow, and check the actual stored pressure through `Record`, `FinishStep`, queue and synchronization.
- Establish eligibility and resources before mutation. **Never retry or switch solvers on partially mutated state.** Distinguish safe rejection, solve-local restoration, containment and whole-cycle recovery. Keep production execution independent of regression probes and test-only decisions. Retire temporary structures once their evidence is preserved.

## 6. Handoff & Commits

- Replace the live handoff at a verified logical boundary: what changed, what remains open, who owns the decision, the next bounded action and when to stop. Record detailed evidence once, in its owning document.
- Commit only at verified logical boundaries: one logical step per commit, each building and passing its tests. Use a type prefix (`feat:`, `fix:`, `diag:`, `trial:`, `docs:`, `chore:`). Do not squash, amend or rewrite existing commits unless the owner asks.
- Before closing a phase or opening a PR, audit document consistency, obsolete instructions, duplicate structures, temporary code and regression-only dependencies.

## 7. Agents & Delegation

The root agent orchestrates: it plans, delegates, integrates and owns final judgment. Subagents stay within their assigned scope. They do not commit, switch branches or launch the game unless the root explicitly assigns the relevant operation. Delegation always stops at one level.

- **Delegate by role, not by habit.** Hand off substantial, independent or specialized work; do small, tightly coupled or blocking work directly.
- **Brief completely.** Give each worker an objective, the context it needs, its write scope, verification criteria and a stopping condition. Assign explicit ownership of shared build, deployment and game-launch resources; never run two RimWorld launches or builds against the same output at once.
- **Match capability to difficulty.** Use the lightest role that can do the job well; raise effort for reasoning depth and model strength for cross-component breadth. Scale the root's own effort to the consequence of the decision.
- **Verify before integrating.** Check consequential worker claims independently, in proportion to risk. Close workers once integrated.

| Role | Use for | Writes |
| :--- | :--- | :--- |
| `explorer` | Inventory, search, locating code and evidence | No |
| `worker` | Bounded analysis, mechanical edits, general implementation | Within assigned scope |
| `investigator` | Deep localized investigation, complex localized implementation | Within assigned scope |
| `analyst` | Cross-component, numerical or physical analysis and integration | Within assigned scope |
| `reviewer` | Independent review of a change, claim or decision | No |

Tool-specific model and effort settings live in the tool's own config, not here: Codex in [`.codex/agents/`](.codex/agents) and [`.codex/config.toml`](.codex/config.toml), Claude Code in [`.claude/agents/`](.claude/agents). Keep role names and intent aligned across both when editing either.

> **North Star:** Optimize for project completion, not for research, documentation, test or delegation volume. Spare capacity never authorizes scope expansion. Keep technical rigor without perfectionism, and turn established findings into maintainable, verifiable software.
