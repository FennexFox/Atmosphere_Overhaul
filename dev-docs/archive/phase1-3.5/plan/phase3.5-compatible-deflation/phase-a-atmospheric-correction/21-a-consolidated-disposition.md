# Phase 3.5-A — consolidated disposition (pre-merge review)

Date: 2026-12-08. **Bounded numerical work packages complete; integrated
acceptance OPEN.** This is a consolidation of accepted and rejected evidence,
not a new experiment or a declaration that A's original exit gate is closed.
Read [technical summary](22-a-technical-summary.md) and [handoff](23-a-handoff.md)
with the [current matrix](../02-regression-matrix.md). Legacy remains default.

## Objective and final disposition

R10 motivates restoring collective atmospheric pressure correction in isolated
nonducted regions while a duct-enabled solver is selected elsewhere. A also
investigated resolving relative pressure modes within eligible duct-connected
components. Do not equate an enclosure ID with a closed algebraic support.
The retained implementations are opt-in restricted atmospheric correction and
coupled multi-aggregate refinement; frozen post-smoothing/terminal projection
are separate experiments, not the selected general runtime policy.

| Work package | Evidence disposition |
| --- | --- |
| Restricted support and first correction (01/04/05) | Source-linked classification and detached proposal; reject incomplete/open/duct/nozzle/overlapping support. Restricted scope only. |
| Multi-aggregate selection and 07c/07d | Scoped runtime numerical PASS after the stored-energy guard; historical A-Jacobi23 rounded ascent remains FAIL. |
| Frozen arithmetic and original cadence | Exact captured arithmetic audits PASS; strict endpoint non-regression did not follow from a final-store envelope. |
| Widened precision and single-store alternatives | Offline only; none of the nonbaseline original-24-sweep combinations met the strict Legacy endpoint gate on 08a. |
| Schedule selection and holdouts | Offline exploration complete; 4/12/20 empirical candidate, counterexamples retained; not the runtime default. |
| Post-smooth and terminal (08g–08j) | Native restricted experiment PASS; no general schedule, matched cost, all-norm or full-map guarantee. |
| Integrated A/C/B candidate | OPEN: support, combined operator, topology/exclusions, matched trajectories and physical gates still required. |
| E4 | Closed measurement milestone; no performance parity claim. |

## Primary evidence ledger

- [0007a failure/0007b audit](experiments/06-multi-aggregate-roundoff-verification.md): historical refined B v4 run completed 40 cycles but the original validator failed four projected-residual checks (maximum 3.819713028e-6 versus 1e-6). The restricted rational rounding proof is a separate verification revision, not a retroactive PASS or a global tolerance change. [09](experiments/09-multi-aggregate-stored-energy-guard.md) records the later A-Jacobi23 ordinary rounded energy ascent +2.773234081e-10 and guarded uniform-storage fallback.

- [07c/07d](verification/10-multi-aggregate-runtime-verification.md):
  `AO-0007c-short-candidate.zip` SHA256
  `e895ecea2a12e2cc3301c53ccd603136deb0b33a474469532310a8ee20016b0d`;
  `AO-0007c-long-and-control.zip` SHA256
  `b3afbc8a8fc3164c3fde5170a160d7cca2c28202ee6bbd5d876de9d1eeebdf6d`.
  Dirty build on `b1b4d58c70dbb3addf299186f81a97aaf6a399f1`, MVID
  `aaf8620e-db85-4f52-9a05-27bdb816a099`. 38/38 completed/independent
  inspect_run, 34/34 matrix traces, 872/872 hashes, 2,440 measured cycles.
  Short candidate: 1,559 accepted, one rejected, 480 skipped coarse records;
  180 refined corrections and one 35-cell uniform-storage fallback. Long C:
  500 cycles per arm, 1,500 accepted coupled corrections each; not a long
  refined-support certificate. Historical coupled/atmospheric correction
  counts are distinct. The report retains paired CSV and exact caveats.
- B-OriginalVent (fixture name, not Phase B): conditional reference RMS at
  first open cycle 0.000161782 Pa candidate vs 26.5737724 Pa control. Each
  reference fixes its own observed operator/boundary; the runs do not share
  matched elapsed ticks/source histories. B-VentDoor mean-pressure difference
  reaches 102.63 Pa and regional peak-wind difference 0.74404 m/s. Do not claim
  these differences isolate physical effects of the algorithm.
- [08f](experiments/16-frozen-schedule-holdout.md): actual frozen inputs show
  4/12/20 wins vs original Legacy on 6/6; matched schedule 5/6. Synthetic
  original Legacy 3/4; matched 4/4. The 400 Pa matched and weak-face synthetic
  failures remain. Native candidate not run on the new geometries.
- [08j](verification/20-native-terminal-projection-verification.md):
  `AO-0008i-native-terminal.zip`, clean revision
  `f271df4530c09fbdec9967d76e0cd16b3ea5920d`, MVID
  `90e05286-8516-48b5-bc7a-ba381bfe4ef7`. 8/8 runs, 166/166 files, 64,746
  isolated cell-stage outputs; two seed pairs (200,200)/(800,800) Pa.
  Isolated reference energy 0.002319582 -> 0.000550618 at 200 Pa;
  0.036946264 -> 0.008766351 at 800 Pa (Legacy to terminal). Conditional duct
  pressure RMS 0.008559431 -> 0.000537837 Pa and 0.035351784 -> 0.002660012 Pa.
  Four actual uniform shifts pass the storage certificate; duct RMS residual
  rises relative to post-smooth alone. No universal norm improvement.

All raw archive identities, validation scopes and original tolerances are in
linked evidence. The current consolidation did not independently rerun these
historical binaries or .NET. The terminal experiment uses a conditional 35-cell
component and a 297-cell isolated support, not the entire atmosphere.

## Unresolved gates and successor ownership

Preserve the broad strict Legacy comparison beyond the selected frozen supports,
including original-cadence positive endpoint gaps, independent geometries,
Jacobi and generalized runtime support. Integration with C's implicit port
block/B's changing operator must be designed and checked rather than assumed.
B04/B05 own dynamic support/response and excluded boundaries; B06/D own matched
integrated trajectories and accounting. No additional frozen repeats of
already accepted states are required without a concrete defect. Neither A's
numerical evidence nor E4 authorizes production promotion or Phase 4.

The pre-merge source-layout change is tracked separately in
[A/C integration and cleanup audit](../04-ac-integration-and-cleanup.md).
Its post-relocation runtime and frozen Native smoke checks passed (0046); see
the linked audit for evidence and limits. A integrated acceptance remains OPEN.
