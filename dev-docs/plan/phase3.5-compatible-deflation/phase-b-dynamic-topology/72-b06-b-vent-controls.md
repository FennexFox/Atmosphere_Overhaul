# B06-0008 — matched interior-vent controls on B v4

Status: controls NOT RUN. Review 71 and the historical Phase 3 basic duct
controls and closure. 0007 R10 aggregate assembly equivalence accepted;
R10 and actual Jet physical HOLD, D accounting and Phase 4 unchanged.

## Purpose and frozen request

Phase B still owns the historical B v3 multi-aggregate defect mechanism.
The current launcher requires B v4; use the existing B04-pinned prepared
B v4 save, SHA256 `989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd`
(from current B04Validate), not an exact original B v3 replay. Never change
fixture schema, save or physical model to force reproduction. Find the
existing prepared root by descriptor, creator, marker and actual save hash;
refuse missing/ambiguous roots. No fixture preparation or automatic retry.
Same RW17 binary as 0007, Default scenario, Profile Off, SOR24, warmup 0,
40 cycles, 200 Pa seed and 200 Pa lobe option (B fixture uses its existing
room seed rules), fan 0:0, door 0:0, insideA grille 0:1, duct 0:1. Use ordinary
MatrixTrace, no experimental flags, no new candidate dispatch.

| Order | Solver | Interior vent | Purpose |
| --- | --- | --- | --- |
| 1 | Legacy | 0:0 | Closed 15-cell negative control |
| 2 | CoupledCoarse | 0:1 | Open 31-cell comparator |
| 9 | Legacy | 0:1 | Open 31-cell positive diagnostic control (after independent controls) |

Collect the safer controls before the expected defect arm. Stop on the
first incomplete or inconsistent run, preserve evidence; do not label an
abort or a Legacy instability as a solver PASS. If the positive control
fails to reproduce, retain HOLD rather than adjust loads or tolerances.
Existing synchronized fixture safety stops remain unchanged (20 kPa, 50 m/s,
1000 Q for partitioned fixture), not physical acceptance gates. No new
intra-sweep safety claim. The launcher handles client closure on validation
failure; no automatic escalation.

## Evidence and interpretation

Use inspect_run.py and inspect_matrix_trace.py, 40 solves/120 corrections,
actual 24 sweeps, expected dispatch, matching DLL and saved bytes. Bind
vent topology to each correction, verify actual 15/31-cell enclosure and
2/3 aggregate counts through existing inspector; fan command and actual
spin/head/watts zero, not necessarily zero passive flow. Compute historical
projected residual amplification count (post > max(1e-6, 1.001 * pre)),
Legacy aggregate-stage amplification, maximum post residual and exact vs
recorded terminal flow gap; preserve all raw records. For the bounded
mechanism reproduction screen require Legacy closed zero amplification,
Legacy open at least one amplified correction, CoupledCoarse open zero
amplification and peak post projected residual <=1e-6. These are diagnostic
comparisons, not universal convergence or conservation criteria. Record
regional thermal/pressure/wind extrema and actual ticks separately, no
physical equivalence claim. If any screen fails retain evidence and HOLD.
No candidate acceptance threshold set until controls reviewed. A later
candidate protocol must account for open duct-connected multi-aggregate
support, not assume the R10 unported aggregate policy solves this case.

## Independent controls batched at owner request

Between the first two vent controls and the final Legacy-open run, execute
four R13 temporal-probe controls (C v1, R09 and R10, Legacy and CoupledCoarse,
40 cycles each; MatrixTrace for R10 only), and two R14 ordinary Jacobi23
controls (B v4 closed vent, fan stopped, Legacy and CoupledCoarse, 40 cycles,
MatrixTrace). Follow the historical [R13 validation](../../phase3-runtime-regression/05-temporal-validation.md)
and [R14 procedure](../../phase3-runtime-regression/04-special-settings.md).
0003/0003a and 0006 supply existing probe-off context, not same-DLL paired
trajectory equivalence. Validate R13 actual temporal observation through
inspect_run; R14 actual Jacobi23 path and 8/16/23 correction schedule through
inspect_run/inspect_special and matrix trace. These are current ordinary
path controls, NOT affine temporal integration or powered/dynamic
WeightedJacobi qualification. No R14-C stiffness divisor or powered Jacobi
escalation. Stop on any harness/incomplete evidence failure; a well-formed
but failed diagnostic reproduction screen does not invalidate independent
completed controls. The Legacy-open diagnostic is last to avoid an expected
instability blocking other arms. Do not waive physical HOLD or perform tuning.

Expected 9 Native runs, 360 total cycles, 840 trace corrections (7 traced
runs), approximately 45–65 s each, ~7–10 min Native and ~8–11 min total;
~240–450 ticks per ordinary run, temporal runs may differ. One shared
build/deploy and managed/Python pass. No C# change,
run four managed suites and full Python suite, rebuild/deploy and require
same 0007 DLL identity. No R10/R09 rerun, no commit or push. Other R01–R04,
affine R13/R14, integrated A/B/D, general aggregate cap policy and cleanup remain OPEN.

## 0008 result review

Archive `AO-phase35-b06-0008-20261209T014529Z-804b49b5.zip`, SHA256 `c32be6dff1a54e75795bb179f7284117d73e29d19cf6fa1359cf4ba1da10eedf`. Outer 195/195, inner 205/205, source 60/60. All nine runs completed 40 cycles; managed and Python 723 PASS/2 skipped, same 0007 DLL. Legacy closed 0/120 amplification, open 74/120 (117/120 enclosure-stage), max projected residual 21.3164205, max final Record gap 18.0578714 solver units. CoupledCoarse open 0/120, peak 2.1318699e-8 and exact Record. Legacy open peak Q 27.8699, min 10.507 C, diagnostic positive NOT solver PASS. R13 four and R14 two ordinary controls PASS their bounded harness checks. Independent raw metrics and manifest replay 9/9; full original temporal validator not re-executed here. Native 417.886 s, total 453.739 s. Next [73](73-b06-b-vent-affine.md); physical HOLD unchanged.
