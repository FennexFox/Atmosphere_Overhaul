# Duct pressure coupling — development roadmap

Resume from the [live decision](phase3.5-compatible-deflation/01-progress-and-handoff.md#current-decision)
and its [next steps](phase3.5-compatible-deflation/01-progress-and-handoff.md#resume).
The handoff owns work order. This roadmap owns project goals and phase dependencies.

## Goal and sequence

Stop the violent airflow reversals and cooling that can occur when ducts
connect complex rooms. Deliver a playable RW1.7 fix that preserves AO's
physical models, unaffected rooms, no-duct behavior and existing saves.
Judge the same build on stability, accepted transport, responsiveness and
safe operation through edits and reloads.

**Why feasibility matters during Phase B.** The [playability review](phase3.5-compatible-deflation/05-playability-review.md)
connects a reproducible Legacy failure to a specific pressure correction
and flow record mismatch. Delayed updates change the forcing experienced
by the player. Compare accuracy and whole-update cost together before
expanding into scheduling or persistence. Keep numerical acceptance and
Phase 4 optimization separate. Use the [owner decisions](phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions)
for scope and the [matrix](phase3.5-compatible-deflation/02-regression-matrix.md)
for acceptance.

| Phase | Scope | Status / exit gate |
|---|---|---|
| [0 — Development environment](phase0-development-environment/00-master-plan.md) | Reproducible isolated build/deploy | Established on 1.7; 1.6 validation out of scope |
| [1 — Native performance instrumentation](phase1-native-performance/00-master-plan.md) | Original solver instrumentation and benchmark protocol | Implemented; controlled legacy comparison remains to be run |
| [2 — Native duct pressure solver](phase2-native-duct-pressure/00-master-plan.md) | Port v4 reference numerical behavior, diagnostics, tests | Merged; native C# harness 7/7 passed; Phase 2 gate complete |
| [3 — Runtime regression](phase3-runtime-regression/00-master-plan.md) | Verify reference path, quantify compatibility/convergence regressions | Phase 3 evidence collection complete on 1.7 (bounded results, FAIL/NOT RUN retained); [closure](phase3-runtime-regression/06-validation-closure.md) |
| [3.5 — Compatible deflation](phase3.5-compatible-deflation/00-master-plan.md) | Stabilize coupling and preserve convergence in mixed maps | Integrated A/B open, physical quality on hold, D not run. See the [acceptance contract](phase3.5-compatible-deflation/02-regression-matrix.md) and [live disposition](phase3.5-compatible-deflation/01-progress-and-handoff.md) |
| [4 — Performance optimization](phase4-performance-optimization/00-master-plan.md) | Reduce allocations and CPU cost without numerical regressions | Requires numerical acceptance and workload rebaseline |
| [5 — Final verification and upstream review](phase5-upstream-review/00-master-plan.md) | Candidate validation, documentation, proposed PR | Requires explicit review |

## Document ownership

- Existing Phase 1 master and implementation documents are historical records;
  [later validation status](phase1-native-performance/02-validation-status.md)
  distinguishes instrumentation smoke evidence from a controlled baseline.
- Phase 2 master/implementation and [experiment record](phase2-native-duct-pressure/03-experiment-history.md)
  describe completed work and limits. The Phase 2 documents and regression matrix
  from commit 08 are present in the merged development history.
- The detailed R01–R14 matrix is retained at
  [phase2-native-duct-pressure/02-regression.md](phase2-native-duct-pressure/02-regression.md)
  as the canonical procedure for Phase 3 and later repeated regressions.
- Phase 3.5 implementation plans and experiments live under
  [phase3.5-compatible-deflation](phase3.5-compatible-deflation/00-master-plan.md);
  [phase3-model-analysis](phase3-model-analysis/README.md) retains the static closure
  and migration index. Replace the handoff at each logical increment.
  Record approved changes in their owning contract or decision record.
- Future phase master plans specify goals, non-goals, dependencies, acceptance
  criteria, and expected deliverables. Use the handoff for dependency status.

## Shared working rules

Use small, reviewable commits. Record the revision, relevant dirty inputs
and test results. For runtime evidence include loaded DLL identity, game
version, mod list, solver configuration, clocks and save or scenario.
Keep a clean Legacy/reference path available for comparison on fresh state.
Keep local tools, saves, logs, binaries, generated objects and machine-specific
paths outside upstream changes. Do not mutate Workshop files or activate both
AO copies sharing the same package ID. Use disposable saves.

Preserve shared 1.6/1.7 sources and existing runtime layout. No new save fields
or physical-model changes without explicit design review. Keep numerical
and performance diagnostics separate and off by default. Distinguish a
projected residual from full-cell convergence and both from physical mass/energy
conservation. Do not silently change old metric definitions. Record PASS, FAIL,
NOT RUN, HOLD or BLOCKED per scenario. Verify the requested outcome directly.

Proceed to the next phase only after review of the previous phase's gates.
Phase 3.5 and Phase 4 require separate design/implementation review. No automatic
upstream submission, production default switch, or release is authorized by this
roadmap.
