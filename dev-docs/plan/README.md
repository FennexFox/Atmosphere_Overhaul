# Duct pressure coupling — development roadmap

**Current B10 execution-boundary checkpoint (0012r verified):** [137 — verified scope and next-agent handoff](phase3.5-compatible-deflation/phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md). 947 Python PASS / 2 SKIP, five managed suites, RW17 Release and 40 ordinary-owned nominal collections PASS; 0011a AfterQueue/AfterDrain containment PASS. Execution-boundary development checkpoint only, not B or production closure. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. Older current/next/pending statements below are dated historical snapshots; 137 governs next actions.

**Post-merge B10-0001 (proposed designation):** PR #4 merged at `b0434ce8`; see [126 — production admission and recovery contract](phase3.5-compatible-deflation/phase-b-dynamic-topology/126-production-admission-recovery-contract.md). Static audit and proposed design only; prior PR preparation/next-action entries are historical. No cap, default or gate change. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

Status snapshot: B09-0026 verified; intermediate development PR preparation.
See [current handoff](phase3.5-compatible-deflation/01-progress-and-handoff.md)
and [B09 PR readiness](phase3.5-compatible-deflation/phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md).
E4, bounded C, B01/B02/B03a/B03b and scoped B04 SOR24 are closed.
Bounded B05/B06, paced FanLong, isolated 600/1600/4000 Pa decay, selected tracer
transfer, request/policy refactor and same-DLL Legacy/inactive regression have
positive evidence within their contracts. Integrated A/B, generalized R01,
production admission/fallback and full accounting remain OPEN; historical
physical HOLDs retained. Powered/dynamic WeightedJacobi23 is owner-deferred.
Legacy default; D NOT RUN, Phase 4/5 blocked.

Historical Phase 2 review: Phase 2 PR #1 merged into `develop` at
`f46bc2013edd7182094cce39f3a6e3184e088c13`; review follow-up `a592cbe0987fd58bcde69673d6852c8119452deb`
passed seven native-linked C# groups, 1.7 Release build/deployment and opt-in
smoke test on the developer machine. Profiling comparison included seven
sessions; one large tail-latency anomaly did not reproduce on the extra run.
No isolated lock-cost or performance equivalence claim. Stiff coupling remains
an explicit Phase 3/3.5 limitation; all PR review threads were closed (one
administratively deferred). Legacy remains default. Original upstream baseline
`ecb798d3f7ac27d50995355416da2c1593107e8f`.

## Goal and sequence

Fix the inconsistent native duct/atmosphere pressure coupling, preserve AO's
physical models and no-duct behavior, restore compatible convergence acceleration,
and deliver a measured, reviewable upstream change. Numerical correctness and
compatibility precede production optimization.

| Phase | Scope | Status / exit gate |
|---|---|---|
| [0 — Development environment](phase0-development-environment/00-master-plan.md) | Reproducible isolated build/deploy | Established on 1.7; 1.6 validation out of scope |
| [1 — Native performance instrumentation](phase1-native-performance/00-master-plan.md) | Original solver instrumentation and benchmark protocol | Implemented; controlled legacy comparison remains to be run |
| [2 — Native duct pressure solver](phase2-native-duct-pressure/00-master-plan.md) | Port v4 reference numerical behavior, diagnostics, tests | Merged; native C# harness 7/7 passed; Phase 2 gate complete |
| [3 — Runtime regression](phase3-runtime-regression/00-master-plan.md) | Verify reference path, quantify compatibility/convergence regressions | Phase 3 evidence collection complete on 1.7 (bounded results, FAIL/NOT RUN retained); [closure](phase3-runtime-regression/06-validation-closure.md); Phase 3.5 open, not release-ready |
| [3.5 — Compatible deflation](phase3.5-compatible-deflation/00-master-plan.md) | Restore consistent coarse acceleration in mixed maps | In progress: A bounded investigations and E4 complete; C closed; B03b and B04 scoped SOR24 closure; bounded B05/B06/B08/B09 evidence and policy refactor reviewed; production admission/fallback OPEN; powered weighted HOLD deferred; integrated A/B OPEN, D NOT RUN |
| [4 — Performance optimization](phase4-performance-optimization/00-master-plan.md) | Reduce allocations and CPU cost without numerical regressions | Blocked pending numerical acceptance; E4 priorities recorded |
| [5 — Final verification and upstream review](phase5-upstream-review/00-master-plan.md) | Candidate validation, documentation, proposed PR | Planned; explicit review required |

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
  and migration index. Read and update the Phase 3.5 handoff, gate matrix and
  decisions/backlog with each logical increment.
- Future phase master plans specify goals, non-goals, dependencies, acceptance
  criteria, and expected deliverables. Update their progress only with evidence.

## Shared working rules

Use small, reviewable commits. Record source revision (including dirty diff),
loaded DLL identity, game version, mod list, solver configuration, save/scenario
and test result. Keep a clean legacy/reference path available for comparison.
Keep local tools, saves, logs, binaries, generated objects and machine-specific
paths outside upstream changes. Do not mutate Workshop files or activate both
AO copies sharing the same package ID. Use disposable saves.

Preserve shared 1.6/1.7 sources and existing runtime layout. No new save fields
or physical-model changes without explicit design review. Keep numerical
and performance diagnostics separate and off by default; distinguish a
projected residual from full-cell convergence and both from physical mass/energy
conservation. Do not silently change old metric definitions. Record PASS, FAIL,
NOT RUN, or BLOCKED per scenario; lack of an error log is not proof of success.

Proceed to the next phase only after review of the previous phase's gates;
Phase 3.5 and Phase 4 require separate design/implementation review. No automatic
upstream submission, production default switch, or release is authorized by this
roadmap. Future decisions below are proposed, not completed work.
