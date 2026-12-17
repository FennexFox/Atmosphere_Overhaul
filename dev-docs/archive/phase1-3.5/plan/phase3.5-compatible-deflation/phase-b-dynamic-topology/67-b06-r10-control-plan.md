# B06-0003 — R10 matched control refresh

## Purpose / ordering

The bounded actual atmospheric coefficient gate is accepted in [66](66-b06-affine-coefficient-projection.md).
The next critical integrated gate is R10 (large unducted space and narrow
passage on the same duct-enabled engine). Phase 3 records R10 as FAIL for
nonselected-region convergence/thermal-pressure response despite eligible
duct correction. See [Phase 3 closure](../../phase3-runtime-regression/06-validation-closure.md)
and the [matrix](../02-regression-matrix.md). Prior nominal 200 Pa controls
are historical; current shared affine joint basis must preserve numerical
support and improve the missing nonselected response. Do not declare
Legacy physical truth. Collect matched current reference evidence before
arming an R10 affine candidate. R01 generalized high-pressure decay remains
required; its historical A 4000 Pa seed exceeds the current affine 2000 Pa
hard cap and needs a separate predeclared bounded protocol or explicit
review, not an implicit cap increase. R02–R04/B-v3 defect replay, R09/R13/R14
and longer/integrated matrix remain OPEN. No change to original scope.

## 0003 exact arms

Two fresh isolated C v1 R10 runs; Legacy first, CoupledCoarse second.
Exact prepared C v1 SHA256 `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`,
12/12/9/1, 200/200 Pa, SOR24, Off, warmup 0, 40 measured cycles, one run
per solver, MatrixTrace. No B04/B05/B06 candidate, temporal, source or
other probe. Stop on first failed launch/validation; export incomplete
prefix. Current existing fixture guards and evidence checks unchanged;
no new physical acceptance thresholds applied retrospectively. Preserve
regional residuals (ductRoom/A/B/corridor), trajectory/thermo/flow data,
actual timing and completion ticks. Compare equal cycles only as numerical
work, not matched physical time; preserve cadence mismatch as limitation.

CoupledCoarse additionally uses `-B06R10ControlRows`: internally reuse the
existing read-only B04/B05 control capture and env selector with distinct
`v2-r10` value; output separate `b06R10ControlRows` / schema
`ao.b06.r10-control-rows.v1`. No change to historical v1 schemas. Only exact
R10 passive two-floor-port response (2578/2585), no sky/nozzle/fan, F0=0,
existing fixed stencil, selected solve 1/20/40 setup and actual Record,
6 full row snapshots. Preserve selected duct group cell IDs. Incompatible
shape, changed represented operator, missing or stale Record, conflicting
probe, or bad direct reference fails this observation. No worker disk I/O
or new solver operation. Reuse `audit_b06_projection.row_math` to calculate
one independent sparse reference per selected Record and normalized/unscaled
residual. Also retain actual regional residuals from the existing trace,
which use the historical face-form arithmetic; do not conflate the two.
`CONTROL_COLLECTED_NOT_CANDIDATE_PASS` is only reference collection. Next
review these controls and predeclare R10 candidate limits before adding an
explicit fixture-owned affine request. Legacy full row/reference not claimed.

## Execution and maintenance

Native 2 runs x 40 cycles (80 total), no repeats. Historical normal control
cadence ~6 ticks/cycle; full row/trace collection may increase elapsed ticks.
Estimate Legacy ~40–55 s and CoupledCoarse ~50–75 s, total Native ~90–130 s,
whole script ~3–4 min (host/trace dependent); use comparable control workload,
not 0012a fault or 0002 low-pressure projection as cycle timing. Build and
run four existing managed suites, entire Python suite, same RW17 deployment
identity, export original run IDs, review in package; no auto commit/push.
Observer is fixture-only and must be consolidated/retired in B closure review.
Actual Jet physical HOLD and physical accounting/Phase 4 remain unchanged.
Preparation environment: exact reconstructed 0002 sources, Python tests and
patch checks only; Windows PowerShell, C# compile and Native NOT RUN.

## 0003 review and 0003a observation repair

0003 completed both 40-cycle Native runs (Legacy 48.036 s / 266 measured
elapsed ticks; CoupledCoarse 50.623 s / 278 ticks; whole script 131.007 s).
Outer 114/114, nested 44/44 and 52/52 submitted normalized source blobs
verified. Python 699 PASS, 2 skipped, managed and RW17 build/deploy PASS
as reported. Legacy evidence passes the unchanged offline checker. Its
MVID is `fd4cd354-6c6b-47c1-96d7-07dfb723bccd`. CoupledCoarse completed
transport but matrix trace disabled itself at selected solve 20:
`DynamicGuardedNative: B06 R10 passive C response`. Only 19 solve ends,
57 corrections and the solve-1 full row pair are present. Prefix is not
full control acceptance. Keep the 0003 failure archive and Legacy control.

The observer incorrectly required F0=0 at every selected solve; the first
solve had zero intercept, but actual correction rows show F0=(+0.101487367,
-0.101487367) at solve 2 and (-0.007136317,+0.007136317) at solve 19.
DuctNetwork.Prepare uses inertia * previous GrilleQ and ChainQ in its
linearized head; the prepared intercept includes that history even without
fans/sky. Do not change the solver or reset this physical state. 0003a keeps
all existing geometry, owner, no-fan/sky/nozzle and fixed within-solve row
contracts, requires finite two-port intercepts balanced to 1e-10 times
max(1, |F0[0]|, |F0[1]|), and checks actual setup/Record F0+Yp. Existing
reference solves already include F0. This is an observation contract repair,
not a quality-limit change. Reuse the unchanged 0003 Legacy control under
its original DLL identity (different build from 0003a); observer-only
change is inactive for Legacy. Repeat only CoupledCoarse 40 cycles. Do not
claim same-binary comparison or physical trajectory equivalence. Expected
Native 45–65 s, whole script 1.5–2.5 min, ~240–350 ticks, based on 0003
control timings; instrumentation may change cadence. No auto commit.
Candidate thresholds and R10 physical disposition remain OPEN.

## 0003a reviewed disposition

0003a completed 40/40 CoupledCoarse cycles; observer, common validation and
three full-row references PASS. Archive `AO-phase35-b06-0003a-20261209T004058Z-5dc1ef00.zip`, SHA256
`44307e8fd0809003f4996368f2f684d133819afac70c0d8f364775e720ae87f3`. Outer 108/108, two nested archives 44/44, source blobs
52/52 independently verified. Legacy report exactly reproduced; all
CoupledCoarse scalar differences <=1.71e-13 after local sparse replay.
704 Python PASS, two skipped; reported four managed projects and RW17
build/deploy PASS. Native 52.434 s / 324 measured ticks, whole 89.439 s.
Legacy MVID from 0003 retained; new CoupledCoarse MVID 1627aa3b-868e-4cd1-9889-ca9b8c8d17af.
Control max RMS A/B/corridor 0.178909/0.176757/0.039533 (all 40 trace
ends); Legacy 0.004619/0.004551/0.000524. Legacy final nonduct mean gauge
about -295 Pa, CoupledCoarse about -7 to -4 Pa. Do not infer physical
truth from either. Different DLLs and elapsed ticks (266 vs 324).
Candidate thresholds, exact scope and next execution in [68](68-b06-r10-affine-candidate.md).
