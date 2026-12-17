# Phase 3.5 — stable duct coupling in ordinary play

Deliver one RW1.7 candidate that stops growing vent reversals, preserves
unrelated rooms and carries the pressure solution through to accepted
transport at a usable cadence. Keep Legacy default. Use the
[roadmap](../README.md) for dependencies beyond this phase.

## Navigation and document ownership

- Start with [01 — live handoff](01-progress-and-handoff.md#current-decision). Read [05 — playability review](05-playability-review.md) for rationale and [03 — owner decisions](03-decisions-and-backlog.md#owner-decisions) for scope.
- The [limited gameplay trial readiness](trial-readiness.md) side check prepares disposable Normal play without reopening G-0023 or changing D/4 gates.
- Use [02 — acceptance contract](02-regression-matrix.md) for the exact gates. Trace supporting observations through the [B topic index](phase-b-dynamic-topology/README.md).
- See [A](phase-a-atmospheric-correction/README.md), [C](phase-c-base-coupling/README.md), [A/C integration](04-ac-integration-and-cleanup.md), [D](phase-d-physical-accounting/README.md) and [evidence](evidence/README.md) for stage-specific records.

## Starting point

Reuse 3.5-0 [reconstruction](../phase3-model-analysis/00-master-plan.md)
and the [model reference](../../simulation-model/README.md). Phase A established
[bounded support and storage checks](phase-a-atmospheric-correction/21-a-consolidated-disposition.md).
[E4](evidence/E4/22-e4-performance-results.md) measured an earlier path.
[C](02-regression-matrix.md#historical-c-comparison) tested frozen passive
coupling including cases without eligible coarse support. A change to the
base iteration must revisit that evidence. None establishes integrated A/B
behavior on dynamic maps.

## Phase B — from reproduction to play

**Technical exit under [0267](03-decisions-and-backlog.md#b10-0267-delegated-technical-exit--2026-12-14).**
The [handoff](01-progress-and-handoff.md) records the selected source,
evidence and remaining limits. The questions below preserve the route
to this decision. The initial 0052 candidate restriction was superseded
within B by 0099.

Use the [B contract](02-regression-matrix.md#b--dynamic-and-excluded-conditions)
throughout. The following order spends effort on the earliest question
that could rule a candidate out. Each action stays within its own approval.
A comparison, solver selection, runtime trial and production activation
are separate decisions.

### 1. Is a smaller repair worth testing?

Follow the [bounded proposal and stop rules](05-playability-review.md#work-order-after-challenge)
only if approved. First verify reconstruction of the
[twelve archived starts](05-playability-review.md#archived-comparison-inputs).
Compare the proposed correction with refined SOR24 and Immediate 36/7 at
identical starts. Preserve valid fine aggregates and sweep semantics. Advance
each solve through its own stored corrections. Compare worst cells, regional
errors, flow and guards alongside measured work, allocation and estimated
whole-update cost. A frozen solve cannot demonstrate decay over time.

| Finding | Decision |
| --- | --- |
| Control mismatch, missing rows or incomparable timing | Stop on failed reconstruction. Mark the affected claim BLOCKED or unverified and identify the missing evidence. |
| Material regression or no credible cost margin | Stop the repair. Retain the approved Immediate path for comparison. |
| Credible gain with unresolved coverage | Challenge the surviving path on the decisive failures below. A limited result needs explicit review before any narrower claim. |

If the alternative is declined or fails, decision 0052 still applies.
For Immediate, identify a measured cost that could plausibly close the
whole-update gap. If neither path has a credible route, bring the owner
the size of the shortfall, options and gameplay consequences. Do not
automatically start a scheduling, batching or save redesign.

### 2. Does the result survive known failures?

Use independent references and source-linked managed tests before new
Native work. Carry forward evidence only where the implementation, input
and question match. Include failed controls and later solves.

- Challenge no-coarse and nonport errors, late pressure failures, R14-C stiffness,
  multiple networks, changing Choke epochs and generalized R01. Preserve
  [C guards](02-regression-matrix.md#c--robust-base-coupling-independent-of-coarse-eligibility)
  and approved exposure limits. Keep the original AO_Test save excluded.
- Check R10 unrelated rooms, R09 inactive dispatch and ordinary powered
  fan, door and grille transitions. Retain support, storage and thermal
  dispositions. A narrow operating target under 0085 leaves the applicable
  open, sky and nozzle regression obligations in place.
- If the change leaves a required failure untouched, drop the general
  claim. Bring coverage, cost and safety evidence to the owner before
  changing the sole approved integration candidate under 0052.

### 3. Can one build run safely under ordinary game clocks?

For the reviewed path, plan an isolated opt-in RW1.7 build. Separate
solver decisions from regression state and test-only kernels. Verify
eligibility, resources and rejection before mutation. Exercise fault
containment, queue ownership and save boundaries before relying on live
play. Never retry or switch solvers on partially mutated state. Report
solve-local restoration, containment and [whole-cycle recovery](phase-b-dynamic-topology/126-production-admission-recovery-contract.md)
separately. Keep unresolved recovery requirements visible.

For each proposed Native check, specify fixtures, launch count, clock,
cycle and sweep limits, estimated runtime from comparable runs and stop
conditions. After runtime approval, use one identified DLL and settings
for both cases below. Start each comparison from a fresh disposable copy.

1. **B v4.** With the fan stopped, open, hold and close the interior vent.
   Schedule by elapsed game ticks. Preserve the original solve-indexed
   traces as diagnostic controls.
2. **Independent complex layout.** Use a branched network, multiple connected
   rooms, unrelated rooms and ordinary powered edits. Follow idle, sustained
   forcing, shutdown and recovery. Include pause, save/reload and connection
   changes. Check for lost or duplicate transfers.

Track signed flow and pressure envelopes, worst cells, wind, cooling and
actual damage. Distinguish growing oscillation from damped reversals. Join
stored pressure, operator epoch, `Record`, `FinishStep`, queue and synchronized
state to the gas and energy actually accepted. Compare elapsed, represented
and source ticks, update age, gaps, work, allocations, TPS, frame P95,
stalls and memory over sustained play. Judge playability at Normal under
[0231](03-decisions-and-backlog.md#b10-0231-owner-decision--2026-12-14). Apply [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14)
to delayed work. Verify restored cadence and control response without
accumulating lag. Retain six-tick recovery while economical. Protect
meaningful inputs, original recipients and actual delivery. Prioritize
ordinary building, removal and operating changes. Prefer stock SafeSaver
with pre-grid settlement and AO failure protection. Compare bounded
variable steps in Phase 4-B.
Apply [0244](03-decisions-and-backlog.md#b10-0244-owner-decision--2026-12-14)
before major changes and further tests. Tie investment to a blocked
B gate and compare cheaper paths and replacement costs. Keep elapsed
history and receipts independent of interval policy where practical.
A late update alone does not block B. Under
[0266](03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14)
defer exceptional saturation recovery only with unsaturated Normal
evidence, protected existing saves and no economical safe approximation.
Resolve it before activation. Send further headroom and accelerated work to Phase 4. [Speed goals](phase-b-dynamic-topology/199-b10-speed-goals.md)
remain provisional. Return unsafe execution, growing debt or unexplained
transients to review before scaling up.

### 4. What can pass to D?

Review all applicable [integrated A/B and C obligations](02-regression-matrix.md),
including selected source and flow accounting and every required transition.
Verify a real, nontrivial live affine operator change **within a solve**.
Frozen inputs and changes between solves cannot demonstrate this.
[195](phase-b-dynamic-topology/195-b10-immediate-live-epoch.md) covers
controlled Immediate behavior through Record only.

Preserve FAIL, HOLD and unverified cases. Pair the
result with ordinary-play evidence and limits for that candidate. A short
successful run cannot close the matrix. After B/C acceptance, hand the
same candidate and remaining physical questions to [D](phase-d-physical-accounting/README.md).
After the verified D oxygen entry fix, [general duct integration](general-duct-integration/README.md)
reached bounded technical exit under G-0023. Resume D accounting on the
reviewed opt-in candidate after the logical integration commit. Requalify
affected paths without reopening completed B experiments indiscriminately.
After D review, complete [experiment cleanup and equivalence checks](phase-d-physical-accounting/README.md#post-d-cleanup)
before [Phase 4](../phase4-performance-optimization/00-master-plan.md) measurements.
Hand off actual workloads, event clocks, coverage gaps and accepted
transfer references for the 4-A analysis, 4-B comparisons and 4-C review.

## Design constraints

At fixed linearization use `F(p) = F0 + Ys S^T p`, `B = A + S Ys S^T`
and `r = b - Ap - S F(p)`. Each retained basis `Z` uses `Z^T B Z` and
`Z^T r` on the actual stored pressure. Include boundaries and exact duct
contributions without an extra conversion. Verify against a dense reference
or independent numerical derivative. Refresh affected rows, support and
response on topology, scaling, choke or coefficient changes. Keep nozzle
footprints explicit even at zero request. Guard singular systems and caps.

In `DeflateEnclosures` and `DuctsCoarse*`, preserve aggregate resolution,
refresh the residual after storage and include duct response in any
remaining enclosure shift. An exact aggregate solve spanning the enclosure
basis makes another projection redundant in exact arithmetic. Finite work
can leave a residual. Check it. The independent Legacy shift and
`DeflateRegionMeans` omit required duct terms. Avoid duplicate corrections.
Record exact flow once at the accepted pressure on the current operator.
Keep the isolated v4 reference available on fresh state.
