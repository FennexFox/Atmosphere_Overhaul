# Phase 3.5-A — 08a frozen roundoff history instrumentation

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: implementation / manufactured Python tests. Native build and clean matched capture required. This increment is observational and does not change solver arithmetic, dispatch, thresholds or defaults. It is separate from the 07c/07d runtime closure.

## Restricted proof domain

Prepared C v1 Default, 12x12 rooms, length 9 width 1 corridor; 297 isolated atmospheric cells; fixed SOR24, complete closed enclosure, uniform positive storage, beta=0, no grille/nozzle or crossing effective/physical faces. Compare Legacy (managed or packed SOR) and CoupledCoarse with FrozenPressure + FrozenCoupled + AtmosphericCorrection. Existing frozen request does not allow MultiAggregate; the isolated atmospheric region is disjoint from the duct support. No duct-block or multi-cycle bound is claimed.

Capture optional `roundoffHistory` inside `frozen-pressure.json`, only for supported 297-cell, 24-sweep enclosure-deflation requests. Observe the actual omega map and the isolated pressures before and after every sweep and after corrections at 8,16,24 (51 stage records, 27 maps). At each boundary the native capture checks every fixed row against the initial row, and before a sweep checks the effective RHS and omega. Legacy after-sweep observation follows the choke update; if the isolated input changes, the history is invalid. Capture errors invalidate the new history audit, not historical frozen endpoint validation. No extra capture during ordinary gameplay. The existing total byte cap remains. The script is fail-closed on missing/error histories, nonidentical initial states, different omega, unobserved pressure writes, or a rejected required candidate correction. Existing independent atmospheric support/pressure/coupled validators run first.

## Mathematical certificate

Let `A` be the exact symmetric storage-plus-face matrix assembled from captured binary32 coefficients, `b=rhs+alpha*pn`, and `||x||_A=sqrt(x^T A x)`. For each stage define `T_k` as the common exact-real arithmetic map. A red/black SOR sweep is a sequence of coordinate updates with relaxation in (0,2). An exact 24-pass coarse GS correction is a sequence of exact line minimizations in aggregate indicator directions, followed by a constant enclosure direction. Every such map is nonexpansive in the A-norm, since its linear error map is a relaxed A-orthogonal projection. Composition preserves nonexpansivity. The order is native aggregate ID order. The ideal map is a specified reference, not bitwise replay of C#/Burst.

For observed native stages `p_k`, compute `d_k=p_k-T_k(p_{k-1})` using rational arithmetic on the captured binary values. Then `||p_k-x_k||_A <= ||p_{k-1}-x_{k-1}||_A + ||d_k||_A` for ideal trajectory `x_k=T_k(x_{k-1})`. Same initial vector gives a bound by the sum of all local defect norms. Each square root is rounded *up* to a dyadic rational with resolution 2^-80 by integer arithmetic. Sum the two native-path bounds to bound their endpoint difference `B`. With `r_L=b-A p_L` and `a_min>0`, `|E_C-E_L| <= ||r_L||_2/sqrt(a_min)*B+B^2/2`. Exact endpoint gap and exact squared norm checks precede reporting.

The local defect includes coefficient packing, arithmetic ordering, intermediate binary32/64 rounding, and any other deviation from the specified exact map; it is **not** a rounding-only attribution. A large local defect could reflect a wrong algorithm. The certificate bounds propagation of observed implementation discrepancies in this restricted run, not a prospective hardware-independent worst-case error or physical mass conservation. A positive exact endpoint energy gap remains a strict Legacy non-regression failure (`strictLegacyEnergyNonRegression=false`), even if inside the propagation envelope. Do not use this envelope to relax the gate. If needed, a later increment must independently audit native local arithmetic and distinguish other algorithmic deviations.

## Run on a clean build

Review and commit instrumentation before building (the existing comparator requires clean source and matching build commit). Run the existing Python suites and C# source-linked test groups. Rebuild/deploy after commit. Run two one-cycle prepared C replays:

```powershell
$since = Get-Date
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver Legacy -FrozenPressure -Measure 1 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -FrozenPressure -FrozenCoupled -AtmosphericCorrection -Measure 1 -CloseOnCompletion
.\Tests\RuntimeRegression\ExportRegression.ps1 -Since $since -AllRuns -IncludeIncomplete -Output "$env:USERPROFILE\Downloads\AO-0008a-frozen-roundoff.zip"
```

Run `python Tests/RuntimeRegression/audit_roundoff_history.py LEGACY_ROOT CANDIDATE_ROOT` on the original matching isolated run roots. Exit 0 means certificate/evidence consistency, not a strict Legacy energy PASS; inspect the explicit verdict and per-stage defects. Preserve nonmatching runs; do not change tolerances or auto-retry. No performance/E4, R14-C or production-default change.
