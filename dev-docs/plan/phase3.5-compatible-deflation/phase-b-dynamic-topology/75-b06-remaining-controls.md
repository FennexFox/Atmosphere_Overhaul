# B06-0011 — remaining high-pressure and staged fan controls

Read [74](74-b06-b-vent-aggregate.md), [73](73-b06-b-vent-affine.md),
[70](70-b06-r10-review-and-r09-sentinel.md), [master](../00-master-plan.md),
[matrix](../02-regression-matrix.md), and the historical
[basic controls](../../phase3-runtime-regression/02-basic-duct-controls.md).

## Scope and rationale

0010 passed bounded vent refinement. Remaining R01 generalized pressure decay
and longer R03/R04 are original B06 obligations. Use exact existing C v1 and
B v4 prepared saves, not the excluded original 31-cell AO_Test save. No new
C# or solver changes, no candidate launch, no change to caps, physics,
relaxation, or eligibility. Rebuild must match 0010 DLL SHA256/MVID exactly.
These are controls to establish candidate admission, not physical truth.

R01-style C v1, R10 active passive duct, lobe differential fixed 200 Pa,
duct-room seed 600 and 1600 Pa. Each 40 cycles, Legacy and CoupledCoarse,
MatrixTrace. C includes the existing unported lobes; do not call it the
historical A geometry. 1600 Pa tests a higher perturbation below the
existing 2000 Pa affine hard ceiling; 600 Pa is an intermediate, lower-flow
control because terminal flow may exceed existing candidate limits even
below the pressure cap. The historical 4000 Pa stress lies outside that
ceiling, not waived or approved. No authorization to relax pressure/flow
caps; use measured controls to decide whether an admitted candidate or
explicit unresolved limitation is appropriate. Report pressure decay first
crossings at 90/95/99% of seed removal and sustained tail separately, peak
flow, pressure, temperature, wind, projected residual and Record mismatch.
Legacy not the equation truth; these are measured descriptive metrics.

R03/R04-style B v4 closed internal vent, fan command `0:0,50:10,100:50,150:100,250:0`,
350 cycles, Legacy and CoupledCoarse, seed 200/200 Pa. This reuses the original
historical staged fan protocol (B v2 originally), 50/50/50/100/100 stages;
no long MatrixTrace (capture limited to first 40); use full synchronized
trajectory, fan and topology CSV plus existing run/evidence validation.
Report stage endpoints, peak gauge/wind/Q/temp, actual spin/head/watts and
signed chain flow, shutdown/recovery. Existing candidate 2000 Pa/4 Q,
17–24 C screen retained as comparison only, not an ordinary control abort
threshold. A control outside it does not authorize raising it; investigate
before long affine candidate. No claim of steady state or full physics.

## Execution contract (NOT RUN)

Six independent launches in order: C-600 CoupledCoarse, C-600 Legacy,
B-long CoupledCoarse, B-long Legacy, C-1600 CoupledCoarse, C-1600 Legacy.
Four short traces, 480 correction records; 2 long nontrace runs; 860 measured
cycles, warmup zero, Off, SOR24, no temporal/Jacobi or other probes. Common
managed/Python tests and RW17 build once. Each launch independently copies
pinned save and verifies source/build/launcher identities. Existing harness
abort and validation rules unchanged. Stop on structural/launcher failure
or incomplete evidence (potential client left open); preserve evidence ZIP.
Well-formed but unfavorable descriptive results do not stop other runs.
No automatic retries, commit, push or promotion. Estimated short 45–65 s
per run, long 80–130 s each (historical 6–8 ticks/cycle and 500-cycle timing
reference, not actual long B-v4 timing), Native ~6–9 min, total ~7–10 min.

No repeated accepted 0010 arms, R09, R10, real Jet or low-pressure proof.
Pending: review controls before candidate admission; R13 affine temporal,
general aggregate selection and cap rollback, integrated A/B, D, R10/Jet
physical HOLD, repository-wide closure audit, deferred powered WeightedJacobi23.
Legacy default unchanged, Phase 4 blocked.

## 0011 reviewed result

Archive `AO-phase35-b06-0011-20261209T023642Z-adf2618c.zip`, SHA256 `62ccf923e3020ef2cbabc19e2ac2633a7583ebacab2e44f2496b34f288ede592`. Outer 170/170, inner 132/132, source blobs 65/65 independently verified. Submitted four managed projects PASS, Python 736 PASS/2 skipped, build/deploy PASS, identical DLL SHA256 `D4967738172920ECA5AC199FDE6097F5CE9BF9768AFF8A7F172226083B7C9CD9` / MVID `442012ce-1594-41da-aa40-c9eabe054225` as 0010. Six controls 860/860 complete, Native 346.563 s, total 386.388 s. Raw CSV maxima, decay crossings, matrix correction norms/schedule and final flow gaps and long fan stage summaries independently recomputed. Full common validators not independently rerun. See external review-0011.json.

600 Pa max terminal Q 4.58938/4.59434 (CoupledCoarse/Legacy); 1600 Pa 12.31027/12.32358. 99% mean duct-room seed reduction at cycle 4 sustained through cycle 40 for all. No projected residual amplification. First CoupledCoarse correction BEFORE exact Q 42.17253 and 112.41828, respectively; first correction Y and nominal seed pressure estimate 47.00848 and 125.35595 Q (not actual affine setup evidence). C-v1 R10 affine caps 20 scratch/6 Record Q; 600 terminal fits 6 but not the indicated scratch scale, 1600 terminal exceeds 6. Original 4000 Pa also above hard cap. Do not arm these candidates, relax caps, or label R01 complete; characterize/resolve admission later. 200 Pa R10 is prior bounded evidence only, not high-pressure R01.

B long controls: 350 cycles each, both elapsed 2125 ticks, 77.153/77.988 s. Fan spin .099326/.497300/.999977 at stages 10/50/100%, zero at final stop. Head 4.69664/81.72055/312.23019 Pa CoupledCoarse, 4.70879/81.79833/312.45169 Pa Legacy. Max gauge 313.84/1106.50 Pa, min temperature 17.81475/17.12326 C; bathroom mean final -115.01875/-1106.49382 Pa. Both within existing bounded B screen. Actual longer affine cadence differs; no steady-state/physical proof from control endpoints. Next [76](76-b06-long-fan-affine.md).
