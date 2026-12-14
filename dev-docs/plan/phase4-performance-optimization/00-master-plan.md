# Phase 4 — sustained performance of the accepted candidate

## Entry and objective

Start after review of [Phase 3.5](../phase3.5-compatible-deflation/00-master-plan.md),
including [D](../phase3.5-compatible-deflation/phase-d-physical-accounting/README.md).
Check the [handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md)
and [Phase 4 entry rules](../phase3.5-compatible-deflation/02-regression-matrix.md#phase-4-entry).
Earlier feasibility work, including [B07](../phase3.5-compatible-deflation/phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md),
does not open this phase.

Determine which ordinary and stressed workloads the accepted RW1.7 build
can sustain without growing delay, lost simulation time or material
regression. Establish the workload, speed and performance criteria for
review from controlled measurements. Keep the [gameplay goals](../phase3.5-compatible-deflation/phase-b-dynamic-topology/199-b10-speed-goals.md)
provisional until reviewed. Six ticks at 60 TPS give about 100 ms for an
entire update in that example. Faster-speed support remains a policy decision.

## Accelerated play handoff

[Owner decision 0231](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0231-owner-decision--2026-12-14)
assigns whole-simulation optimization for Fast and Superfast to Phase 4.
B checks Normal. Preserve [256](../phase3.5-compatible-deflation/phase-b-dynamic-topology/256-b10-accelerated-vent.md)
and [310](../phase3.5-compatible-deflation/phase-b-dynamic-topology/310-b10-unheld-speeds.md).
In 310, bounded workers 7–40 represented 204 of 576 Fast source ticks
and 204 of 864 Superfast ticks. Incoming/subsequent missed slots were
2/60 and 3/107 respectively. Do not extrapolate from a traced historical
build. Remeasure on the accepted build and cover the full pipeline.
Even removing the measured affine span alone left some updates too slow.
No authority for speed limits, compulsory waiting or new support claims.
The entry review above still applies.

## Measure before selecting work

1. Pin Release revision, DLL, hardware, game version, mods, saves, settings,
   actual path, iterations, speed, clock and event schedule. Use the B v4
   vent and independent complex powered layout from B, a capacity-limited
   case and unaffected paths. Compare Legacy and the candidate at the same
   requested speed on fresh copies. Keep the isolated reference where
   applicable. Check speed sensitivity within each solver too.
2. Use repeated matched windows including sustained play. Separate startup,
   steady load, transitions and recovery. Use Summary for timing with
   numerical diagnostics off. Collect Detailed attribution and accuracy
   separately. Preserve prior raw baselines and explain mismatched work.
3. Report TPS, frame P95, stalls, synchronization rate, gaps, update age
   and outstanding work. Compare represented time to elapsed and source
   ticks, including vent/fan response and cumulative accepted transfers.
   Profile preparation, worker, collection and synchronization. Report
   median, mean and P95 costs, allocations, memory trend and GC context.
   Keep process-wide effects distinct from measured solver costs.

If sustained performance meets reviewed needs, document headroom and
stop tuning. Otherwise rank changes by measured whole-update impact,
correctness risk and maintenance cost. Show how much of the gap each
could plausibly close before implementing it.

## Conditional optimization

Use the [backlog](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#phase-4-optimization-backlog-not-prerequisites-to-c)
as options. [E4](../phase3.5-compatible-deflation/evidence/E4/22-e4-performance-results.md)
profiled Clean Coarse. Its hot loops and allocation estimates apply to that
implementation. Check compatible packed SOR/port work and reduced-operator
assembly first where present on the accepted path.

- For packed sweeps, verify indexing, coefficients and refreshed RHS.
  Both colors must see the same lagged duct input. Avoid duplicate corrections.
- Prefer eliminating redundant work and reusing buffers with standard
  CoreCLR APIs. Test sentinels, resize, early exit, exceptions and ownership.
  Cache only with verified invalidation for topology, coefficients, support,
  boundaries, scaling and timestep. Never reuse stale residuals or exact flow.
- Consider portable SIMD before platform-specific dependencies. Require
  measured scaling evidence for dense-kernel changes. No automatic solver,
  GPU, scheduling, iteration-budget or physics redesign.

## Exit review

Keep each optimization independently reversible. Compare before and after
at equivalent accuracy. Build Release, run linked tests and independent
references, and repeat affected topology, failure and play checks. Return
iteration, operator or guard changes to B and affected timing, forcing or
transport evidence to D. Reject unexplained regressions.

Deliver matched measurements, scaling limits, remaining risks and a
recommendation for [Phase 5](../phase5-upstream-review/00-master-plan.md).
If the path still cannot keep up, quantify the shortfall and seek a
decision on coverage or design. Record the impact and explicit review
of any deferral. Unused optimization ideas do not block exit.
