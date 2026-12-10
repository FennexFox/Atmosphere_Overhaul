# Phase 4 — Measured solver optimization

Status: blocked pending Phase 3.5 numerical acceptance. E4 attribution is complete;
[measured E4 results](../phase3.5-compatible-deflation/evidence/E4/22-e4-performance-results.md)
and [decisions/backlog](../phase3.5-compatible-deflation/03-decisions-and-backlog.md)
are the current performance baseline and priority source. Clean Coarse solve
+90.9%, local step +25.4%; no game-wide MSPT or production parity claim.
The main measured cost is ordinary SOR relative to Packed SOR; assembly
allocation is the next priority, then separation of diagnostic evidence from
necessary numerical guards. Prioritize compatible Packed SOR first after
numerical acceptance. The historical candidate list below is retained as
implementation guidance, not extra mandatory Phase 3.5 work.

## Goal and entry conditions

Reduce pressure-solver allocation/GC and execution time while retaining the
reviewed Phase 3.5 numerical behavior and no-duct paths. Freeze matched reference
workloads and numerical/performance baselines from Phases 3–3.5. Do not change
physics, pressure iteration budget or convergence policy merely to gain speed.

## Prioritized plan

1. Reuse the `groupOf` workspace per engine. Preserve initialization/sentinel
   invariants; resizing, early returns, exceptions, and topology changes must not
   leak stale assignments. Begin with simple reuse, not a cache of the operator.
   Historical Detailed run estimates 415.74 MB of 417.07 MB assembly allocation
   from this array alone (984 corrections on 325x325). A ~90.8% pressure allocation
   reduction was predicted for that workload, not measured. Re-baseline if the
   Phase 3.5 design changes the workspace structure.
2. Profile the unpacked SOR hot path (historically 78.7% pressure time) and
   repeated worker/closure allocations; measure worker and caller costs separately.
   Integrate Packed SOR only after checking packed indexing, coefficients and
   changing effective RHS for every full sweep. Both colors must see the same
   lagged duct RHS; no stale packed entries or duplicated duct corrections.
3. Evaluate topology/basis and operator caching only with explicit validity keys
   or invalidation for connectivity, grille/duct/fan state, timestep/pressure
   scaling, coefficient/sky/choke changes, nozzle exclusion and buffer ownership.
   Do not cache exact flow or residual across pressure changes. Prefer reuse over
   speculative caching. Test cache hits and invalidation against uncached reference.
4. Reuse remaining small buffers if measured useful. Assess larger group counts,
   port counts and maps; dense solve was only ~0.003 ms per solve in the historical
   small-group sample, so optimize it only if scaling measurements warrant it.
5. Adaptive sweeps and iterative choke scheduling require separate numerical
   validation and review. If proposed, measure residual and physical response
   at equivalent accuracy, not just reduced sweep count. No automatic feature
   parity claims; defer if the accuracy tradeoff is unresolved.

## Measurement and gates

One logical optimization per commit; keep comparison path and rollback simple.
Build Release, run linked C# tests and independent checks, then repeat selected
Phase 3 scenarios plus any affected topology/invalidation tests. Record actual
solver path, sweeps, median/mean/P95 and allocation bytes per solve, whole-step
cost and GC context in repeated matched fixed windows. Numerical diagnostics off
for performance, on for separate correctness runs. Do not equate allocation
reduction to speedup or process-wide GC to AO alone. Include stable legacy,
isolated reference and integrated candidate comparisons as applicable.

Deliver measured per-change before/after results, source rationale, regression
status, scaling curves/tables and remaining limitations. Establish performance
acceptance thresholds using controlled Phase 3/3.5 measurements; no fabricated
fixed speedup target. Reject or revert changes with unexplained numerical or
performance regression. Phase 5 begins only after reviewed results.

Current dependency (2026-12-09): bounded B03b/B04 and B05/B06 engineering
evidence does not satisfy the original integrated Phase 3.5 gates. Actual
passive in-solve affine coefficient change is verified (B06-0002); R01
admission, full R03/R04, general admission and selected source/flow accounting
remain OPEN/HOLD. Powered/dynamic WeightedJacobi23 remains owner-deferred.
Cadence confounds the physical comparisons, but no formal Phase 4 entry or
upstream production promotion is authorized. See the [current handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Owner approved a narrow B07 diagnostic increment within Phase B (2026-12-09); see [83](../phase3.5-compatible-deflation/phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). This is not entry to Phase 4 and does not authorize optimization or change acceptance criteria.

## Owner platform priority and B07 follow-up (2026-12-09)

RW17 (RimWorld 1.7) is the primary supported development, build and validation target for this project. The owner reports 1.7 has officially released and explicitly directs that 1.6 compatibility is desirable only when incidental: it must not constrain architecture, optimization choices or the critical path. Do not add a 1.6 fallback, conditional implementation or separate test/build campaign solely for compatibility. Do not deliberately break compatibility when no tradeoff is needed; do not remove historical 1.6 files, change package metadata or relocate shared sources as part of this decision. The 1.6/Source directory is still the shared input to the RW17 build. Existing fixture/build identity pins (including 1.7.5028 rev893) are reproducibility constraints for this batch, not a claim about the latest game revision. If a later game build differs, rebaseline explicitly instead of silently weakening the pin. All existing A/B/D gates and Legacy default remain unchanged.

B07c is a narrow cadence-enabling exception authorized within Phase B, not Phase 4 entry. Treat E4 priorities as historical; re-baseline the accepted integrated path before selecting Phase 4 hot loops. Prefer measured removal of redundant work and standard CoreCLR memory APIs first; assess existing Packed SOR reuse, then portable SIMD, then hardware-specific intrinsics or Waylith.Jobs only if measurements justify them and the ownership, dependency and numerical contracts remain valid. GPU/solver redesign is not implicitly authorized. No new Phase B prerequisite.
