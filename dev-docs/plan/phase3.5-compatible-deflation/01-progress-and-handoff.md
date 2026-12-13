# Phase 3.5 — progress and handoff

**2026-12-13 · Phase B open · Playability review `8ba0671` after B10-0098**

## Current decision

**Pending owner approval for one offline comparison.** Can a small repair
match the required pressure and flow accuracy on archived B v4 inputs at
a cost low enough to justify wider testing? The [Phase B plan](00-master-plan.md#phase-b--from-reproduction-to-play)
assigns the later oscillation and playability checks to one RW1.7 build.

Legacy still ships as the default. Immediate GMRES (36 steps, seven guarded
sweeps) is the sole approved integration candidate under 0052. It controlled
the short vent history but missed cadence. No playable fix is admitted.
The [review](05-playability-review.md) explains why recording flow later
alone risks publishing a much larger reversal.

## Resume

1. Check the actual branch and dirty tree. The review was on
   `feat/phase35-production-admission`. Read the [work order and stop rules](05-playability-review.md#work-order-after-challenge),
   [owner decisions](03-decisions-and-backlog.md#owner-decisions) and applicable
   [B gates](02-regression-matrix.md#b--dynamic-and-excluded-conditions).
   Check for later owner instructions before acting. A dated run plan
   or passing inspector grants no new trial.
2. **Before approval**, reuse the [archived controls](05-playability-review.md#archived-comparison-inputs)
   if their availability or identity is uncertain. The existing evidence
   already establishes the symptom. If the decision is still open, recommend
   the bounded comparison below with its cost and limits. Do not start a
   new implementation, repeat a Native baseline or resume the save fork.
3. **If approved**, compare one detached repair with the refined SOR24 control
   and Immediate on the same twelve inputs. Retain the native aggregate
   partition and packed sweep semantics where valid. Recompute the residual
   after storage, include duct response in the remaining enclosure correction
   and evaluate terminal flow at the stored pressure. Reproduce archived
   control outputs first. Advance successive sweeps within each solve.
   **Zero game launches.** Actual recording, transport and sustained play
   remain unverified for a new path.
4. **Report the decision.** Show control fidelity, worst cell, regional and
   flow errors, guard outcomes, allocation, measured work and estimated
   whole-update cost. Stop on failed reconstruction, regression or inadequate
   margin. Mark unknowns explicitly. A pass supports review of wider tests
   only. A narrow result needs a domain decision. If declined or ruled out,
   keep Immediate and quantify a cost reduction or a gameplay trade-off.
   No tuning sweep, automatic fallback or acceptance change.

## Gate snapshot

Use this table to find relevant constraints. These are separate evidence
boundaries, not a sequence of tasks. See the [design](00-master-plan.md),
[full matrix](02-regression-matrix.md) and [B evidence index](phase-b-dynamic-topology/README.md).

| Area | Retained result and remaining boundary |
| --- | --- |
| A, E4, C | Bounded [A investigations](phase-a-atmospheric-correction/21-a-consolidated-disposition.md), E4 measurement and [frozen passive C](02-regression-matrix.md#historical-c-comparison) complete. Integrated A/B OPEN. Keep eligibility, stored-energy, unrelated-region and R14-C checks. |
| B numerical | [Immediate](phase-b-dynamic-topology/184-b10-immediate.md) and [open passive](phase-b-dynamic-topology/211-b10-open-passive.md) passed bounded 20/200 Pa screens. General qualification HOLD. Preserve [nonport error](phase-b-dynamic-topology/155-b10-independent-dispatch-checkpoint.md) and [late failures](phase-b-dynamic-topology/162-b10-staged-native-checkpoint.md). [VentCycle](phase-b-dynamic-topology/191-b10-immediate-vent.md) changed support between solves. [Six live changes](phase-b-dynamic-topology/195-b10-immediate-live-epoch.md) reached Record in a controlled projection only. |
| R01–R04 | 0082 accepts [signed decay](phase-b-dynamic-topology/194-b10-r01-accounting.md) and selected execution at 600/1600/4000 Pa. Keep [transport](phase-b-dynamic-topology/205-b10-r01-transport.md), [continuity](phase-b-dynamic-topology/206-b10-r01-continuity.md) and post-start flags. High-pressure gameplay and the original AO_Test save are excluded. [R02](phase-b-dynamic-topology/190-b10-immediate-r02-entry.md) passed both fan-absent layouts. Paced R03/R04 credit is bounded by the [screen dispositions](03-decisions-and-backlog.md#physical-screen-dispositions). |
| Ordinary powered target | 0085 includes conventional fan, door and grille changes. 0087 credits [R05–07](phase-b-dynamic-topology/215-b10-powered-store.md) at 100% within scope. Keep [R06 rejection](phase-b-dynamic-topology/214-b10-powered-transitions.md), bathroom HOLD and special-boundary exclusions. [Short FanRamp](phase-b-dynamic-topology/217-b10-immediate-fan-ramp.md) covers coast-down onset only. [R08](phase-b-dynamic-topology/193-b10-immediate-r08-energy.md) credits stopped-fan split, rejoin and synchronized flow. Retain 500 Pa FAIL and [execution HOLD](phase-b-dynamic-topology/192-b10-immediate-r08.md). Preserve failure capture. |
| Accounting and physics | Selected B source and accepted-flow checks remain partial. Use [checks by changed path](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md) and [integrated scope](phase-b-dynamic-topology/213-b10-integrated-scope.md), including inactive R09. Preserve [R10 rejection and smoke](phase-b-dynamic-topology/208-b10-matched-r10.md), [nominal credit](phase-b-dynamic-topology/209-b10-passive-store.md), [thermal history](phase-b-dynamic-topology/210-b10-wall-history.md) and [Jet HOLD](phase-b-dynamic-topology/212-b10-jet-exterior.md). No repeat of R08, FanLong, nominal or high seeds on old authority. D NOT RUN. Phase 4 BLOCKED. |
| Admission and recovery | [Powered dispatch](phase-b-dynamic-topology/218-b10-powered-dispatch-and-time.md) is bounded. Remove regression dependencies before activation. Verify topology, numerical eligibility and resources before mutation. [Containment](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md) does not establish [recovery](phase-b-dynamic-topology/126-production-admission-recovery-contract.md). Never retry or switch on partially mutated state. |

## Open work by dependency

- **Feasibility belongs alongside correctness.** Use [provisional goals](phase-b-dynamic-topology/199-b10-speed-goals.md).
  Compare actual game time covered, source ticks, update age, frame tails,
  TPS and memory. Keep the [cold twelve rejection](phase-b-dynamic-topology/220-b10-full-map-capacity.md),
  [failed shorter schedules](phase-b-dynamic-topology/223-b10-work-budget.md)
  and [missed launches](phase-b-dynamic-topology/224-b10-structural-trial.md).
  C1 remains experimental. C2 and higher-speed policy are unapproved.
- **Conditional only.** [Waiting](phase-b-dynamic-topology/225-b10-deadline-feasibility.md),
  [batching](phase-b-dynamic-topology/226-b10-boundary-batching.md) and
  partial-interval persistence require a demonstrated dependency. Keep 0097
  [reset accounting](phase-b-dynamic-topology/227-b10-reset-accounting.md)
  and 0098 [original-cell gas obligations](phase-b-dynamic-topology/228-b10-delivery-save.md).
  Detached save checks leave the live grid, spin/take state, pause and reload
  unresolved. A live hold would need safe pre-tick ownership, producer-free
  collection and all-map save success before exit. See upstream
  [#8](https://github.com/h7lu/Atmosphere_Overhaul/issues/8) and [#9](https://github.com/h7lu/Atmosphere_Overhaul/issues/9).

## Maintaining this snapshot

Replace the active decision here when it changes. Keep [05](05-playability-review.md)
as the dated rationale. Record approvals in [03](03-decisions-and-backlog.md#owner-decisions)
and change [02](02-regression-matrix.md) only for authorized gate changes.
Use the [shared rules](../README.md#shared-working-rules) and [evidence discipline](03-decisions-and-backlog.md#evidence-and-commit-boundary).
Past [handoffs](checkpoint-history.md) and experiment instructions are historical.
