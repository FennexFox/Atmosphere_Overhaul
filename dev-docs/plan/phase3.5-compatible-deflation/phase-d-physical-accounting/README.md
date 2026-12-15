# Phase 3.5-D — physical accounting and consolidated regression

## Entry

**Oxygen entry fix verified; bounded GeneralDuct integration reviewed;
D01–D10 not run.** Resume D01–D03 after the integration commit under
[G-0023](../general-duct-integration/README.md#g-0023--integration-exit-audit).
Use the actual integrated build identity and opt-in configuration; the
G-0019 and G-0021b smoke DLLs are historical measured identities, not a
new D accounting run. Preserve Legacy default and the 0266 activation gate.
[0267](../03-decisions-and-backlog.md#b10-0267-delegated-technical-exit--2026-12-14)
hands off `b61e996` with [351](../phase-b-dynamic-topology/351-b10-normal-candidate.md)
as the common Normal reference and linked post-run door checks.
Start from [the gate ledger](../01-progress-and-handoff.md#gate-snapshot).
Retain the R01, FanLong, R08, Jet and independent-room flags.
Use the [350](../phase-b-dynamic-topology/350-b10-stock-connection.md)
tracer as a distinct seeded control. No production admission.

After reviewed B/C acceptance including integrated A/B, take the candidate
identified in the [Phase B plan](../00-master-plan.md#phase-b--from-reproduction-to-play).
Bring its build, configuration, supported cases, ordinary-play observations,
reference inputs, failed controls and remaining physical questions. B owns
selected source and flow checks and unexplained large transients. Consult the
[live handoff](../01-progress-and-handoff.md) and
[scope amendments](../03-decisions-and-backlog.md#owner-decisions) before
proposing new runs.

## Required early fix for queued oxygen mixing

**Focused implementation and verification complete, 2026-12-15.** See
[oxygen verification 0001](01-queued-oxygen-verification.md) for the selected
ordered representation, compatibility, build identities and remaining limits.
Legacy remains the control; D release trajectories are still unverified.

The following records the original defect and its acceptance contract.
PR #5 identified a stale reference in `MixReleasedGasCore`. For each cell
it queued `(releaseO2 - Oxygen.Snapshot[i]) * fraction` as an additive
external delta. `IntervalOffers.ApplyOffers` later called `AddOxygenPercent`
on the then-current state. Earlier cuts may already have changed that state.
For example, ignoring other processes, two successive half replacements
with 100% oxygen starting at 20% give 60% then 80%. Two deltas computed
from the same 20% snapshot give 100%. This is an arithmetic witness,
not a measured game trajectory. Clamping cannot recover the intended mix.

- Keep genuine additive inputs separate. Carry release composition and
  fraction to the receiving cut and mix against its current state. Evaluate
  reuse of `incomingMixWeight` with an oxygen channel alongside heat.
  A summed weight alone loses order. Specify how repeated releases within
  one cut compose, including weights above one and intervening additives.
  Review any change to the physical rule before adoption.
- Cover raw pending offers, sealed cuts and checkpoint recovery together.
  Version changed payloads, keep existing saves readable and never decode
  a historical additive delta as composition.
- Compare identical releases applied immediately and across delayed cuts,
  with and without a cold reload between cuts. Check enrichment, depletion,
  mixed sources, clipping, quantization residuals and exactly-once delivery
  per cell against an independent calculation. Keep Legacy as a control.
  Require agreement for the same ordered inputs before closing this item.

## Reconcile what the game actually applied

Use the [D contract](../02-regression-matrix.md#d--staged-physical-accounting-and-consolidated-regression),
[producer inventory](../../../simulation-model/12-local-source-and-ledger-contract.md)
and [verification rules](../../../simulation-model/13-verification-contract.md).
Trace the first discrepancy from pressure solution through storage,
accepted volume, mixing, queues and synchronized gas and energy. Record
actual time, sources, clamps, topology, weather and pending transfers.
Use each operation's defined units and conservation assumptions.

| Coverage | Question |
| --- | --- |
| D01–D03 | Can closed controls, signed heat/vapor inputs and paired duct exchange be reconciled at each stage? |
| D04–D06 | Can wall delay, open/sky reservoirs and accepted nozzle/jet transfers explain the observed response? |
| D07–D10 | What changes under acceleration, ambient reference shifts, gas quantization and forced R13 temporal testing? Keep the a=2 control. Alternatives need separate approval. |

Compare Legacy, applicable prior paths and the candidate from equivalent
starts under matched elapsed ticks and forcing.
Repeat nominal compatibility and longer controlled histories, including
the B layouts where relevant. Separate solver error, publication delay,
inherited physical limitations and changes to player-visible cooling,
wind or damage. Preserve [screen dispositions](../03-decisions-and-backlog.md#physical-screen-dispositions),
including post-start R01 flags, the R08 500 Pa failure, bathroom drift,
Choke branch validity and unresolved Jet and exterior thermal histories. Record why a physical
quantity is undefined or blocked when the model cannot establish it.

## Exit review

Deliver the D01–D10 accounting, full [R01–R14 dispositions](../../phase2-native-duct-pressure/02-regression.md)
and reproducible evidence of no material regression within the stated
scope. Carry forward earlier failures and untested cases until resolved.
Keep generalized R01 and the historical save exclusion. Return pressure,
execution or selected accounting failures to B. Refer proposed changes
to model, criteria or supported domain to the owner. Record residual
limitations and pin the reviewed build and workloads as the reference
for [post-D cleanup](#post-d-cleanup).
Supply matched inputs, elapsed event schedules, accepted gas and energy
references and failure cases so 4-A can measure limits and 4-B/4-C can
check alternative designs against the same requirements.
Include [Normal recovery](../03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14)
from B. Report elapsed and represented time. Return persistent Normal
lag, missing meaningful inputs or duplicated transfers to B. Preserve
the [exceptional overload limit](../03-decisions-and-backlog.md#b10-0266-owner-decision--2026-12-14).
Further delay reduction and headroom belong to Phase 4. Keep the
fixed six-tick control and the 220 and 322 failures with the
[4-B variable TimeStep comparison](../../phase4-performance-optimization/00-master-plan.md#bounded-variable-timestep-for-accelerated-play).

For historical dependencies see the [B06 gate review](../phase-b-dynamic-topology/80-b06-preclosure-audit.md), [repository audit](../phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md), [B08 checkpoint](../phase-b-dynamic-topology/92-b08-bounded-checkpoint.md) and [B09 handoff](../phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md).

## Post-D cleanup

After D exit review and before [4-A](../../phase4-performance-optimization/00-master-plan.md)
measures sustained performance, prepare a separate, reviewable cleanup
against the accepted D revision. During D retain the checkpoint and receiver
controls, optional amount tracing and forced R13 comparison needed for D10.
Retain the compile-gated GeneralSmoke/GeneralTopologySmoke regression
until this cleanup review; evaluate removal or consolidation against the
G-0019 and G-0021b evidence.

1. **Classify by use.** Trace callers, build flags, launcher switches,
   linked tests and offline readers. Review the B03b–B09 replay paths,
   B10 solver comparisons, cost probes and Python tools. Retire obsolete
   interventions with their switches and temporary outputs. Preserve
   reproducible failed controls, pinned evidence, required readers and
   maintained regressions. Check B06 proof dependencies before removing
   B03b helpers. Record the remaining use of each retained experiment group.
2. **Separate shared behavior first.** Preserve the delivery ledger,
   `aoDuctDelivery` and `aoDuctHistory` save keys, `CaptureRecoverySnapshot`
   and collection of completed but unconsumed gas tasks (`B07bPendingTask`).
   Isolate fixture decisions, fault injection and receipt writers from
   ordinary execution. Check the RW1.7 shared source glob and compiled
   paths. Keep only the instrumentation needed for reproducible controls
   and Phase 4 measurements, with detailed probes off for baseline timing.
3. **Verify the handoff.** Build RW1.7 Release for Legacy default and the
   opt-in candidate. Compare affected paths against D on matched inputs
   using pinned evidence and linked tests first. Check stored pressure,
   accepted transfers, queue ownership, edit and save/reload behavior as
   applicable. Use isolated Native runs only for unresolved runtime questions
   under the existing launch rules. Stop on unexplained differences and
   return them to the owning gate before timing.

Record both revisions, DLL identities, flags, checks and remaining limitations
in the handoff. Start 4-A on the verified cleaned build with D's workloads.
[Phase 5](../../phase5-upstream-review/00-master-plan.md) still audits the
actual staged package and any probes introduced during performance work.
