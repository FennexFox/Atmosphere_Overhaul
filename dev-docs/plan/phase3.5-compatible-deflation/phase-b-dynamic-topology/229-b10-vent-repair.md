# B10-0099 — Same-start vent repair

**Delegated decision under [0099](../03-decisions-and-backlog.md#owner-decisions).
Reject the packed two-stage repair.** Keep 0052 Immediate as the integration
reference. Six completed solves fail on neighbors of the outdoor port even
though every completed projected check passes. Neither changing the energy
guard nor recording flow later could qualify this result.

## Frozen comparison

At `4dd9966` plus this change on `feat/phase35-production-admission`, excluded
the existing RuntimeRegression README edit, generated obj/bin and graph files.
RW1.7 source links checked. The only shared change makes GuardedPortBlock partial
so the managed test can reuse its private guards. No runtime selection or launch.

1. Follow [05](../05-playability-review.md#archived-comparison-inputs) for the
   two pinned B v4 histories. Rechecked both 40-cycle Record/queue histories
   and their six full starts each (1/10/11/30/31/40). Before comparison the
   source-linked affine SOR24 matched all stored pressure and recorded flow
   values exactly, plus frame fields, residuals and update receipts. Compare
   each trajectory's own pn, effective faces, raw Y/F0, omega 1.65 and refined
   groups. One frozen epoch per solve. Six fixed callbacks on the source paths.
2. The test transcribes non-Burst packed red/black stores and lagged grille
   updates on one thread. Advance 24 sweeps with no resets. Rebuild and match
   the native aggregate partition, then at 8/16/24 use 24 face-form aggregate
   passes with the ported subset solved together. The small factor uses the
   symmetric preconditioner in place of Legacy LU. Check the actual float
   aggregate store before computing the remaining coupled enclosure solve on
   the represented rows. Use the guarded single-round shift store for that
   solve. Exact flow is evaluated anew at stored pressure. This is a new
   detached variant, without a game Record call.
3. Reuse [73](73-b06-b-vent-affine.md) and [74](74-b06-b-vent-aggregate.md).
   Check both projected partitions, sparse direct solution, full active rows,
   fixed cells, regions, working 2000 Pa / 40 Q and terminal 4 Q. Both stages
   check stored residual contraction. Symmetric cases also require a nonpositive
   interval energy upper bound for the first stage. Only the optional second
   stage can discard an uncertain energy trial while preserving the first store.

| Method | Pass / completed / attempted | Worst cell Pa | RMS / peak normalized residual Pa | Flow error Q | Median ms / MiB allocated |
| --- | --- | ---: | ---: | ---: | ---: |
| Refined SOR24 | 12/12/12 | .036560 | .00009733 / .003034 | 5.087e-6 | 94.08 / 50.88 |
| Immediate 36/7 | 12/12/12 | .000174 | .00000212 / .000110 | 1.262e-7 | 153.42 / 59.99 |
| Packed repair | 4/10/12 | .499436 | .001418 / .170506 | .006864 | 21.72 / 8.17 |

Open 1/10/11/30 and Cycle 1/11 exceed .04 Pa at 2354, 2356 or 2605,
neighbors of port 2355 outside enclosure support. Both first solves also
exceed .001 Pa RMS. Cycle 1 peaks at 2605 in residual and 2354 in pressure
error. Across completed repairs the largest pressure errors in B, bathroom,
vent and independent enclosure were .34120, .14196, .21019 and .03661 Pa.
Original and refined projected sums stayed within 1.86e-8 and 1.09e-5
solver units (limit 1e-4). Peak entry flow 25.047 Q, repaired terminal
1.499 Q. Both solve 40 attempts rejected at aggregate sweep 16, with energy
upper bounds +1.220e-6 and +1.148e-6, respectively. No terminal credit.

One warmup and three timed repetitions per completed arm per input in fixed
order. Medians include managed setup, guards and receipt construction, excluding
the shared control preflight, parsing, comparisons in Python and game integration.
Control timing also checks terminal equality. Failures have no timing credit.
As a sensitivity check only, [222](222-b10-kernel-feasibility.md)'s FanRamp
39.906 ms outside solve plus 245.395 ms times the ratio of detached medians
to Immediate would imply 190 / 285 / 75 ms through sync respectively. This
transfers a different clock and workload, and compares unequal completed sets.
It cannot establish the six-tick budget. The separate 3.37 ms worker addend
in the report excludes collection. No transport, changing coefficients,
thermal response, pacing or recovery credit.

## Reproduce

~~~powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
$runs = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics/isolated-regression'
python -B Tests/RuntimeRegression/audit_b10_vent.py $runs
~~~

Local reviewed report `ao99-vent-reviewed.json` SHA-256
`1FAC9A2F9D80CA4A7E75B74994B46EB7D50021115980DD9A463A68326E40F6F9`,
managed DLL `493c640449a811c811f417f52c94bf985ba4ddba8acb56dae40da34f604c2c05`.
The B06 vent inspector suite passed 15 tests. Independent review confirmed
the common exterior-neighbor failure. A second check added seed maxima,
discard verification and rejection bounds, with identical terminal verdicts.
