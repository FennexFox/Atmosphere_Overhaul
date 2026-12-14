# Phase 4 — sustained performance of the accepted candidate

## Entry and objective

Start after review of [Phase 3.5](../phase3.5-compatible-deflation/00-master-plan.md),
including [D](../phase3.5-compatible-deflation/phase-d-physical-accounting/README.md).
Use the verified [post-D cleanup build](../phase3.5-compatible-deflation/phase-d-physical-accounting/README.md#post-d-cleanup)
for the 4-A baseline and retain the accepted D build as its reference.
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
[Owner decision 0263](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14)
keeps further Normal delay reduction and headroom here after B demonstrates
cadence and control response recovery without accumulating lag, material
input loss or duplicate delivery. Preserve those delay
histories as regression cases. Revisit [checkpoint allocation](../phase3.5-compatible-deflation/phase-b-dynamic-topology/308-b10-ordinary-disjoint.md)
only if whole-update profiling warrants it. Preserve [256](../phase3.5-compatible-deflation/phase-b-dynamic-topology/256-b10-accelerated-vent.md)
and [310](../phase3.5-compatible-deflation/phase-b-dynamic-topology/310-b10-unheld-speeds.md).
In 310, bounded workers 7–40 represented 204 of 576 Fast source ticks
and 204 of 864 Superfast ticks. Incoming/subsequent missed slots were
2/60 and 3/107 respectively. Do not extrapolate from a traced historical
build. Remeasure on the accepted build and cover the full pipeline.
Even removing the measured affine span alone left some updates too slow.
No authority for speed limits, compulsory waiting or new support claims.
The entry review above still applies.

The [owner's planning instruction](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0233-owner-planning-instruction--2026-12-14)
includes a review of the simulation's computational structure. This plan
does not select an architecture or authorize deployment, changes to
physics, tolerances, time policy or official support.

## Phase 4-A — Measure performance limits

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

4. Match elapsed game time, map, settings, events and initial conditions.
   Break down pressure, advection, diffusion, thermodynamics, gas transport,
   input preparation, collection and synchronization. Measure CPU time,
   bytes allocated and copied, memory bandwidth, cache behavior, SIMD
   efficiency, core utilization, serial spans and time waiting for work.
   Separate overlap from critical-path duration. Mark unavailable counters
   and distinguish estimates from direct measurements.
5. For each speed, derive the update budget from the requested tick rate
   and represented ticks per update. Report required and delivered updates
   per second, the shortfall and its uncertainty. Estimate the throughput
   ceiling of the current design from serial work, bandwidth and measured
   scaling. Compare the optimistic saving from each change with the gap.
   If reviewed needs are met, verify headroom in 4-C and stop tuning.
   Otherwise identify which design changes warrant a prototype.

## Phase 4-B — Compare architectures

Choose alternatives from the limits measured in 4-A. Consider fused
traversals, buffer reuse and SIMD on CPU, cache-friendly multicore tiles
and revised task dependencies, and multiresolution or adaptive work.
Consider a GPU-centered path only when the measured deficit warrants it.
Charge halo exchange, resolution boundaries and conservation corrections,
task dispatch, CPU/GPU transfers, synchronization and any fallback work.

For each promising isolated prototype, record the expected end-to-end
gain, comparison workload, time and run budget and stopping conditions
before implementation. Stop a path if even the best credible combined
gain cannot close the gap, if a required invariant fails or if another
measurement cannot change selection. Move to a different structure when
the evidence warrants it.

Check numerical accuracy and conservation on identical inputs against
independent references. Separately compare play at equal elapsed game
time. Rank feasible designs by whole-update cost, throughput, memory,
coverage, compatibility, maintenance and upstream review burden.
Carry only justified changes into integration.

Use the [backlog](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#phase-4-optimization-backlog-not-prerequisites-to-c)
as options. [E4](../phase3.5-compatible-deflation/evidence/E4/22-e4-performance-results.md)
profiled Clean Coarse. Its hot loops and allocation estimates apply to that
implementation. Check compatible packed SOR/port work and reduced-operator
assembly where they contribute to the measured deficit.

- For packed sweeps, verify indexing, coefficients and refreshed RHS.
  Both colors must see the same lagged duct input. Avoid duplicate corrections.
- Prefer eliminating redundant work and reusing buffers with standard
  CoreCLR APIs. Test sentinels, resize, early exit, exceptions and ownership.
  Cache only with verified invalidation for topology, coefficients, support,
  boundaries, scaling and timestep. Never reuse stale residuals or exact flow.
- Consider portable SIMD before platform-specific dependencies. Require
  measured scaling evidence for dense-kernel changes. No automatic solver,
  GPU, scheduling, iteration-budget or physics redesign.

### Bounded variable TimeStep for accelerated play

Before activation, revisit exceptional saturation under
[0266](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14).
At capacity the current isolated owner protects the prior save but
cannot save further progress. Include that risk, accepted work and
usable recovery in the architecture comparison. No routine pause or cap.

Carry forward [0244](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0244-owner-decision--2026-12-14).
Reuse ordered input and event histories, elapsed and applied ticks,
residuals and original-recipient receipts where possible. Reassess
overload storage and fixed-step tuning after architecture comparison.
Any earlier feasibility work needs a separate stage decision.

Under [0242](../phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0242-owner-planning-instruction--2026-12-14),
compare against fixed six-tick (.2 s) sequential recovery on Fast
and Superfast. Preserve [330](../phase3.5-compatible-deflation/phase-b-dynamic-topology/330-b10-normal-service.md)
as a historical Normal control. Re-establish the baseline on the
accepted build and the same hardware, maps, elapsed ticks and events.

Consider extending a calculation interval to cover **actual elapsed
ticks** within a stability bound validated for the current state.
Split at input or boundary changes, including fans, doors and grilles,
and subdivide at the bound. Preserve partial time and ordered accepted
inputs through each split. Never prepay future ticks. Rebuild the
operator, forcing, wall and transport scales for each interval and
validate eligibility before mutation. Twelve ticks is an example only.

Keep [220](../phase3.5-compatible-deflation/phase-b-dynamic-topology/220-b10-full-map-capacity.md)'s
cold initial 41.612695 Q refusal above 40 Q and
[322](../phase3.5-compatible-deflation/phase-b-dynamic-topology/322-b10-sealed-gap.md)'s
different signed volume and received thermal content for 6+6 versus
12. Include cold starts, strong coupling, sustained forcing, edits
inside a proposed interval, shutdown and recovery. Check per-step
accuracy against independent references. At equal elapsed time compare
stability, pressure and signed flow, conservation, actual accepted
delivery by receiver and species, and long-run accumulated differences.
Measure complete cost including preparation and splits, throughput,
lateness and time to drain outstanding work. Apply the same 4-B
stopping rules. No automatic adoption, tolerance, speed or support change.

## Phase 4-C — Select, integrate and verify

Select a design that preserves required accuracy and conservation. Integrate
within reviewed scope. Repeat the 4-A comparison on representative and
high-load maps at Normal, Fast and Superfast. Report sustained throughput,
TPS, P95 frame time and stalls, missed or delayed updates, input and
publication ticks, represented time, and actual accepted gas transfers.
Recheck affected numerical, physical, edit, save, reload and recovery
gates, including safe rejection and ownership under failure.

### Exit review

Keep each optimization independently reversible. Compare before and after
at equivalent accuracy. Build Release, run linked tests and independent
references, and repeat affected topology, failure and play checks. Return
iteration, operator or guard changes to B and affected timing, forcing or
transport evidence to D. Reject unexplained regressions.

Deliver matched measurements, scaling limits, remaining risks and a
recommendation for [Phase 5](../phase5-upstream-review/00-master-plan.md).
Document demonstrated operating ranges separately from official support.
If the path still cannot keep up, quantify the remaining deficit and
costs of alternative designs. Bring that comparison to the owner for a
decision on coverage or design. Record the impact and explicit review
of any deferral. Unused optimization ideas do not block exit.
